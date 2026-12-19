"""Exercise the meal API over ASGI with fake recognizers and real image preparation."""

from asyncio import Event, create_task, gather
from datetime import UTC, datetime, timedelta
from io import BytesIO
from types import SimpleNamespace
from unittest.mock import AsyncMock
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest
import pytest_asyncio
from google import genai
from httpx import ASGITransport, AsyncClient
from PIL import Image
from typesafe_sdk import ChoiceAnswer, NoulAnswer

from backend.app.core.config import settings
from backend.app.data import meal_store
from backend.app.main import create_app
from backend.app.models.schemas import (
    ConfirmMealResponse, DishAlternative, MacroNutrients, PhotoAndDish, PhotoCheck,
    PortionAndToppings, VLMMealAnalysis,
)
from backend.app.services.jev_service import JevClient, JevService
from backend.app.services.scan_pipeline import ScanPipeline
from backend.app.services.vlm_engine import GeminiProvider, VLMEngine, VLMEngineError, VLMInferenceResult

MEALS = "/api/v1/meals"


@pytest.fixture
def com_tam_analysis():
    return VLMMealAnalysis(
        dish_id="com_tam_suon", dish_name="Cơm tấm sườn nướng", dish_type="dry_dish",
        detected_portion="standard", modifiers_detected=["them_trung_op_la"], confidence=0.9,
    )


@pytest.fixture
def backend(monkeypatch, tmp_path, com_tam_analysis):
    monkeypatch.setattr(settings, "CORS_ORIGINS", ["http://localhost:3000"])
    jev = SimpleNamespace(
        check_photo_and_dish=AsyncMock(return_value=PhotoAndDish(
            photo=PhotoCheck(is_food=True, food_score=0.99, is_usable=True, score=0.98),
            dish_id="pho_bo_tai", dish_score=0.9, is_dish_confident=True,
            alternatives=[DishAlternative(dish_id="pho_ga", dish_name="Phở gà", score=0.1)],
            model="jev-test", latency_ms=8,
        )),
        portion_and_toppings=AsyncMock(return_value=PortionAndToppings(
            portion="standard", portion_score=0.9, topping_ids=[], topping_scores={},
            model="jev-test", latency_ms=7,
        )),
        aclose=AsyncMock(),
    )
    vlm = SimpleNamespace(analyze_meal_image=AsyncMock(return_value=VLMInferenceResult(
        analysis=com_tam_analysis,
        provider_used="test:vlm", latency_ms=12,
    )))
    def make_app():
        return create_app(
            pipeline=ScanPipeline(jev=jev, engine=vlm, jev_enabled=True),
            database_url=f"sqlite+aiosqlite:///{(tmp_path / 'api.db').as_posix()}",
            upload_dir=tmp_path / "uploads",
        )

    return make_app, jev, vlm


@pytest_asyncio.fixture
async def api(backend):
    make_app, jev, vlm = backend
    app = make_app()
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield client, jev, vlm
    jev.aclose.assert_awaited_once()


def _jev_reply(*, questions, **kwargs):
    if "dish" in questions:
        return SimpleNamespace(
            model="jev-test", nouls={"is_food": NoulAnswer(noul=0.99)},
            choices={
                "photo_quality": ChoiceAnswer(choice="usable", confidence=0.98, probabilities={"usable": 0.98}),
                "dish": ChoiceAnswer(choice="pho_bo_tai", confidence=0.9, probabilities={"pho_bo_tai": 0.9, "pho_ga": 0.1}),
            },
        )
    return SimpleNamespace(
        model="jev-test",
        choices={"portion": ChoiceAnswer(choice="standard", confidence=0.9, probabilities={"standard": 0.9})},
        nouls={name: NoulAnswer(noul=0.1) for name in questions if name.startswith("topping__")},
    )


@pytest_asyncio.fixture
async def provider_api(monkeypatch, tmp_path, com_tam_analysis):
    """Run real provider adapters around scripted external calls."""
    monkeypatch.setattr(settings, "JEV_DISH_MIN_SCORE", 0.70)
    monkeypatch.setattr(settings, "JEV_IMAGE_MIN_SCORE", 0.05)
    jev_sdk = SimpleNamespace(system_one=AsyncMock(side_effect=_jev_reply), aclose=AsyncMock())
    jev = JevService(client=JevClient("fake-key", "jev-test", 1, client=jev_sdk))

    primary_call = AsyncMock(side_effect=RuntimeError("simulated primary outage"))
    primary = SimpleNamespace(provider_id="test:primary", analyze_image_with_usage=primary_call)
    gemini_call = AsyncMock(return_value=SimpleNamespace(
        parsed=com_tam_analysis.model_dump(mode="json"),
        usage_metadata=SimpleNamespace(prompt_token_count=300, candidates_token_count=14, thoughts_token_count=6),
    ))
    gemini_sdk = SimpleNamespace(aio=SimpleNamespace(models=SimpleNamespace(generate_content=gemini_call)))
    monkeypatch.setattr(genai, "Client", lambda **kwargs: gemini_sdk)
    fallback = GeminiProvider(model_name="gemini-test", api_key="fake-key")
    engine = VLMEngine(primary_provider=primary, fallback_provider=fallback, fallback_enabled=True)
    app = create_app(
        pipeline=ScanPipeline(jev=jev, engine=engine, jev_enabled=True),
        database_url=f"sqlite+aiosqlite:///{(tmp_path / 'providers.db').as_posix()}",
        upload_dir=tmp_path / "uploads",
    )
    async with app.router.lifespan_context(app):
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            yield client, jev_sdk, primary_call, gemini_call
    jev_sdk.aclose.assert_awaited_once()


@pytest.fixture
def upload():
    with BytesIO() as buffer:
        Image.new("RGB", (220, 160), "orange").save(buffer, format="PNG")
        return {"image": ("meal.png", buffer.getvalue(), "image/png")}


@pytest.mark.asyncio
async def test_scan_reject_and_confirm_corrected_portion(provider_api, upload):
    client, jev, primary, fallback = provider_api
    response = await client.post(f"{MEALS}/scan", files=upload)
    assert response.status_code == 200
    scanned = response.json()
    assert scanned["status"] == "recognized"
    assert scanned["source"] == "jev"
    assert scanned["dish_id"] == "pho_bo_tai"
    assert scanned["dish_name"] == "Phở bò tái"
    assert scanned["alternatives"][0]["dish_id"] == "pho_ga"
    assert scanned["nutrition_estimation"]["calories"]["nominal_kcal"] == 510
    assert scanned["review_options"][0]["dish_id"] == "pho_bo_tai"
    assert scanned["review_options"][0]["base_calories"] == 510
    assert scanned["review_options"][1]["dish_id"] == "pho_ga"
    assert scanned["review_options"][1]["base_calories"] == 480
    assert scanned["processing_time_ms"] >= 0
    photo_call, portion_call = jev.system_one.await_args_list
    prepared = bytes(photo_call.kwargs["state"]["photo"].data)
    assert bytes(portion_call.kwargs["state"]["photo"].data) == prepared
    with Image.open(BytesIO(prepared)) as image:
        assert image.format == "JPEG"
        assert min(image.size) >= 280
    primary.assert_not_awaited()
    fallback.assert_not_awaited()

    scan_id = scanned["scan_id"]
    reject_path = f"{MEALS}/scan/{scan_id}/reject"
    response = await client.post(reject_path, json={"rejected_dish_id": "pho_bo_tai"})
    assert response.status_code == 200
    rescanned = response.json()
    assert rescanned["scan_id"] == scan_id
    assert rescanned["source"] == "vlm"
    assert rescanned["provider_used"] == "gemini:gemini-test"
    assert rescanned["dish_id"] == "com_tam_suon"
    assert rescanned["vlm_analysis"]["detected_portion"] == "standard"
    assert rescanned["nutrition_estimation"]["calories"]["nominal_kcal"] == 710
    assert [option["dish_id"] for option in rescanned["review_options"]] == ["com_tam_suon"]
    assert rescanned["review_options"][0]["base_calories"] == 620
    assert primary.await_args.kwargs["image_bytes"] == prepared
    image_part, prompt = fallback.await_args.kwargs["contents"]
    assert image_part.inline_data.data == prepared
    assert image_part.inline_data.mime_type == "image/jpeg"
    assert "pho_bo_tai" in prompt

    confirm = {
        "scan_id": scan_id, "dish_id": "com_tam_suon", "dish_name": "Tên do máy khách gửi",
        "selected_portion": "small", "selected_toppings": ["them_trung_op_la"],
    }
    response = await client.post(f"{MEALS}/confirm", json=confirm)
    assert response.status_code == 201
    meal = response.json()
    assert meal["dish_name"] == "Cơm tấm sườn nướng"
    assert meal["portion"] == "small"
    assert meal["confirmed_calories"] == 586
    assert meal["confirmed_macronutrients"] == {"protein_g": 28.9, "carbs_g": 67.7, "fat_g": 21.4, "fiber_g": 2.0}
    assert meal["applied_toppings"] == ["them_trung_op_la"]
    assert (await client.post(f"{MEALS}/confirm", json=confirm)).status_code == 409
    assert (await client.post(reject_path, json={"rejected_dish_id": "com_tam_suon"})).status_code == 409
    assert jev.system_one.await_count == 2
    primary.assert_awaited_once()
    fallback.assert_awaited_once()


@pytest.mark.asyncio
async def test_confirm_jev_alternative_uses_its_catalogue_without_new_recognition(api, upload):
    client, jev, vlm = api
    scanned = (await client.post(f"{MEALS}/scan", files=upload)).json()
    alternative = scanned["review_options"][1]
    assert alternative["dish_id"] == "pho_ga"
    assert alternative["dish_name"] == "Phở gà ta đùi xé"
    assert alternative["dish_type"] == "soup_dish"
    assert alternative["portion_coefficients"] == {"small": 0.8, "standard": 1.0, "large": 1.3}
    assert alternative["tolerance_percentage"] == 20
    assert alternative["base_macronutrients"]["protein_g"] == 29
    assert alternative["toppings"][0]["topping_id"] == "them_trung_non"

    response = await client.post(f"{MEALS}/confirm", json={
        "scan_id": scanned["scan_id"], "dish_id": alternative["dish_id"],
        "dish_name": alternative["dish_name"], "selected_portion": "large",
        "selected_toppings": ["them_trung_non"],
    })
    assert response.status_code == 201
    meal = response.json()
    assert meal["confirmed_calories"] == 704
    assert meal["confirmed_macronutrients"]["protein_g"] == 44.7
    assert meal["applied_toppings"] == ["them_trung_non"]
    jev.check_photo_and_dish.assert_awaited_once()
    jev.portion_and_toppings.assert_awaited_once()
    vlm.analyze_meal_image.assert_not_awaited()


@pytest.mark.asyncio
async def test_scan_recovers_after_jev_and_both_vlm_providers_fail(provider_api, upload, tmp_path):
    client, jev, primary, fallback = provider_api
    jev.system_one.side_effect = TimeoutError("simulated Jev timeout")
    fallback.side_effect = RuntimeError("private fallback diagnostic")

    failed = await client.post(f"{MEALS}/scan", files=upload)
    assert failed.status_code == 502
    assert failed.json()["error"]["code"] == "recognition_failed"
    assert "private fallback diagnostic" not in failed.text
    assert list((tmp_path / "uploads").iterdir()) == []

    fallback.side_effect = None
    retried = await client.post(f"{MEALS}/scan", files=upload)
    assert retried.status_code == 200
    scan = retried.json()
    assert scan["source"] == "vlm"
    assert scan["provider_used"] == "gemini:gemini-test"
    assert scan["dish_id"] == "com_tam_suon"
    confirmed = await client.post(f"{MEALS}/confirm", json={
        "scan_id": scan["scan_id"], "dish_id": scan["dish_id"], "dish_name": scan["dish_name"],
    })
    assert confirmed.status_code == 201
    assert confirmed.json()["confirmed_calories"] == 620
    assert jev.system_one.await_count == primary.await_count == fallback.await_count == 2


@pytest.mark.asyncio
async def test_manual_catalogue_meal_is_saved_without_recognition(api):
    client, jev, vlm = api
    confirmed = await client.post(f"{MEALS}/confirm", json={
        "dish_id": "pho_bo_tai", "dish_name": "Phở bò tái", "selected_portion": "small",
    })
    assert confirmed.status_code == 201
    assert confirmed.json()["confirmed_calories"] == 408
    jev.check_photo_and_dish.assert_not_awaited()
    vlm.analyze_meal_image.assert_not_awaited()


async def _seed_journal_meal(store, logged_at, calories=586, *, manual=False):
    meal = ConfirmMealResponse(
        meal_id=str(uuid4()), logged_at=logged_at,
        dish_id=None if manual else "com_tam_suon",
        dish_name="Món tự nhập" if manual else "Cơm tấm sườn nướng",
        portion=None if manual else "small", confirmed_calories=calories,
        confirmed_macronutrients=None if manual else MacroNutrients(
            protein_g=28.9, carbs_g=67.7, fat_g=21.4, fiber_g=2.0,
        ),
        applied_toppings=[] if manual else ["them_trung_op_la"],
    )
    await store.save_meal(meal, None, user_note=None if manual else "Bữa trưa", calories_overridden=manual)
    return meal


@pytest.mark.asyncio
async def test_daily_journal_reads_saved_local_day_and_matches_summary(backend):
    make_app, jev, vlm = backend
    app = make_app()
    async with app.router.lifespan_context(app), AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test",
    ) as client:
        store = app.state.meals.store
        await _seed_journal_meal(store, "2026-12-18T16:59:59.999999+00:00", 99)
        first = await _seed_journal_meal(store, "2026-12-18T17:00:00+00:00")
        second = await _seed_journal_meal(store, "2026-12-19T03:15:00+00:00", 432, manual=True)
        await _seed_journal_meal(store, "2026-12-19T17:00:00+00:00", 99)

        params = {"date": "2026-12-19", "timezone": "Asia/Ho_Chi_Minh"}
        response = await client.get(MEALS, params=params)
        assert response.status_code == 200
        assert response.headers["cache-control"] == "no-store"
        result = response.json()
        assert [meal["meal_id"] for meal in result["meals"]] == [first.meal_id, second.meal_id]
        saved, manual = result["meals"]
        assert saved["logged_at"] == first.logged_at
        assert saved["topping_names"] == ["Trứng ốp la"]
        assert saved["portion"] == "small"
        assert saved["user_note"] == "Bữa trưa"
        assert saved["confirmed_calories"] == 586
        assert manual["confirmed_macronutrients"] is None
        assert manual["calories_overridden"] is True
        assert result["summary"] == {
            **params, "meal_count": 2, "calories": 1018, "meals_without_macros": 1,
            "macronutrients": {"protein_g": 28.9, "carbs_g": 67.7, "fat_g": 21.4, "fiber_g": 2.0},
        }
        summary = await client.get("/api/v1/summary/daily", params=params)
        assert summary.status_code == 200
        assert summary.json() == result["summary"]

        browser_alias = await client.get(MEALS, params={**params, "timezone": "Asia/Saigon"})
        assert browser_alias.json()["summary"] == {**result["summary"], "timezone": "Asia/Saigon"}

        utc = await client.get(MEALS, params={**params, "timezone": "UTC"})
        assert utc.json()["summary"]["calories"] == 531
        empty = await client.get(MEALS, params={**params, "date": "2026-12-21"})
        assert empty.json()["meals"] == []
        assert empty.json()["summary"] == {
            "date": "2026-12-21", "timezone": "Asia/Ho_Chi_Minh", "meal_count": 0,
            "calories": 0, "meals_without_macros": 0,
            "macronutrients": {"protein_g": 0, "carbs_g": 0, "fat_g": 0, "fiber_g": 0},
        }

        dishes = (await client.get("/api/v1/catalogue/dishes")).json()
        assert len(dishes) == 30
        com_tam = next(dish for dish in dishes if dish["dish_id"] == "com_tam_suon")
        assert com_tam["dish_name"] == "Cơm tấm sườn nướng"
        assert com_tam["toppings"][0] == {"topping_id": "them_trung_op_la", "name": "Trứng ốp la"}

    jev.check_photo_and_dish.assert_not_awaited()
    vlm.analyze_meal_image.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(("day", "start", "end"), [
    ("2026-03-08", "2026-03-08T05:00:00+00:00", "2026-03-09T04:00:00+00:00"),
    ("2026-11-01", "2026-11-01T04:00:00+00:00", "2026-11-02T05:00:00+00:00"),
])
async def test_journal_respects_daylight_saving_boundaries(backend, day, start, end):
    make_app, _, _ = backend
    app = make_app()
    async with app.router.lifespan_context(app), AsyncClient(
        transport=ASGITransport(app=app), base_url="http://test",
    ) as client:
        store = app.state.meals.store
        await _seed_journal_meal(store, (datetime.fromisoformat(start) - timedelta(seconds=1)).isoformat())
        first = await _seed_journal_meal(store, start)
        last = await _seed_journal_meal(store, (datetime.fromisoformat(end) - timedelta(seconds=1)).isoformat())
        await _seed_journal_meal(store, end)
        response = await client.get(MEALS, params={"date": day, "timezone": "America/New_York"})
        assert response.status_code == 200
        assert [meal["meal_id"] for meal in response.json()["meals"]] == [first.meal_id, last.meal_id]
        assert response.json()["summary"]["meal_count"] == 2


@pytest.mark.asyncio
async def test_journal_default_today_updates_after_confirm_and_validates_query(api):
    client, jev, vlm = api
    confirmed = await client.post(f"{MEALS}/confirm", json={
        "dish_id": "pho_ga", "dish_name": "Phở gà", "custom_calories": 0,
    })
    assert confirmed.status_code == 201
    result = (await client.get(MEALS)).json()
    assert result["summary"]["date"] == datetime.now(ZoneInfo("Asia/Ho_Chi_Minh")).date().isoformat()
    assert result["summary"]["timezone"] == "Asia/Ho_Chi_Minh"
    assert result["summary"]["meal_count"] == 1
    assert result["summary"]["calories"] == 0
    assert result["summary"]["macronutrients"]["protein_g"] == 29
    assert result["meals"][0]["meal_id"] == confirmed.json()["meal_id"]
    assert result["meals"][0]["calories_overridden"] is True

    for path in (MEALS, "/api/v1/summary/daily"):
        for params, code in (
            ({"date": "invalid"}, "invalid_request"), ({"date": "2026-02-30"}, "invalid_date"),
            ({"timezone": "Not/A_Zone"}, "invalid_timezone"), ({"date": "9999-12-31"}, "invalid_date"),
        ):
            response = await client.get(path, params=params)
            assert response.status_code == 422
            assert response.json()["error"]["code"] == code
    jev.check_photo_and_dish.assert_not_awaited()
    vlm.analyze_meal_image.assert_not_awaited()


@pytest.mark.asyncio
async def test_retake_can_be_overridden_by_the_upload_form(api, upload):
    client, jev, vlm = api
    photo = jev.check_photo_and_dish.return_value.photo
    photo.is_usable = False
    photo.issue = "dark"

    response = await client.post(f"{MEALS}/scan", files=upload)
    assert response.status_code == 200
    result = response.json()
    assert result["status"] == "needs_retake"
    assert result["retake_reason"] == "dark"
    assert result["dish_id"] is None and result["nutrition_estimation"] is None
    rejected = await client.post(f"{MEALS}/scan/{result['scan_id']}/reject", json={"rejected_dish_id": "pho_bo_tai"})
    assert rejected.status_code == 409
    jev.portion_and_toppings.assert_not_awaited()
    vlm.analyze_meal_image.assert_not_awaited()

    repeated = await client.post(f"{MEALS}/scan", files=upload, data={"use_photo_anyway": "true"})
    assert repeated.status_code == 200
    assert repeated.json()["status"] == "recognized"
    jev.portion_and_toppings.assert_awaited_once()
    vlm.analyze_meal_image.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(("size", "status", "code"), [
    (10, 400, "invalid_image"),
    (15_000_001, 413, "image_too_large"),
    (16_000_000, 413, "request_too_large"),
])
async def test_invalid_or_oversized_upload_fails_before_recognition(api, size, status, code):
    client, jev, vlm = api
    response = await client.post(
        f"{MEALS}/scan", files={"image": ("bad.jpg", bytes(size), "image/jpeg")},
        headers={"Origin": "http://localhost:3000"},
    )
    assert response.status_code == status
    assert response.json()["error"]["code"] == code
    assert response.headers["access-control-allow-origin"] == "http://localhost:3000"
    jev.check_photo_and_dish.assert_not_awaited()
    vlm.analyze_meal_image.assert_not_awaited()


@pytest.mark.asyncio
async def test_reject_failure_leaves_session_open_and_repeated_dish_is_uncertain(api, upload):
    client, _, vlm = api
    scanned = await client.post(f"{MEALS}/scan", files=upload)
    path = f"{MEALS}/scan/{scanned.json()['scan_id']}/reject"
    body = {"rejected_dish_id": "pho_bo_tai"}
    vlm.analyze_meal_image.side_effect = VLMEngineError("private upstream diagnostic")

    failed = await client.post(path, json=body)
    assert failed.status_code == 502
    assert failed.json()["error"]["code"] == "recognition_failed"
    assert "private upstream diagnostic" not in failed.text

    vlm.analyze_meal_image.side_effect = None
    vlm.analyze_meal_image.return_value.analysis.dish_id = "pho_bo_tai"
    repeated = await client.post(path, json=body)
    assert repeated.status_code == 200
    result = repeated.json()
    assert result["status"] == "uncertain"
    assert result["source"] == "vlm"
    assert result["nutrition_estimation"] is None
    assert result["note"]


@pytest.mark.asyncio
async def test_unsupported_dish_can_be_confirmed_with_custom_calories(api, upload):
    client, jev, vlm = api
    jev.check_photo_and_dish.return_value.is_dish_confident = False
    analysis = vlm.analyze_meal_image.return_value.analysis
    analysis.dish_id = "com_mon_moi"
    analysis.dish_name = "Món mới"
    response = await client.post(f"{MEALS}/scan", files=upload)
    assert response.status_code == 200
    scanned = response.json()
    assert scanned["status"] == "unsupported"
    assert scanned["unsupported_dish_name"] == "Món mới"
    assert scanned["nutrition_estimation"] is None
    assert scanned["review_options"] == []
    assert scanned["vlm_analysis"] is None
    confirm = {"scan_id": scanned["scan_id"], "dish_id": None, "dish_name": "Món mới"}

    missing_calories = await client.post(f"{MEALS}/confirm", json=confirm)
    assert missing_calories.status_code == 422
    assert missing_calories.json()["error"]["code"] == "custom_calories_required"
    confirmed = await client.post(f"{MEALS}/confirm", json={**confirm, "custom_calories": 432})
    assert confirmed.status_code == 201
    assert confirmed.json()["dish_name"] == "Món mới"
    assert confirmed.json()["confirmed_calories"] == 432
    assert confirmed.json()["confirmed_macronutrients"] is None
    assert confirmed.json()["portion"] is None
    vlm.analyze_meal_image.assert_awaited_once()


@pytest.mark.asyncio
async def test_confirm_rejects_invalid_choices_and_saves_only_once(api, upload):
    client, jev, vlm = api
    scanned = await client.post(f"{MEALS}/scan", files=upload)
    confirm = {"scan_id": scanned.json()["scan_id"], "dish_id": "pho_bo_tai", "dish_name": "Phở bò tái"}
    cases = [
        ({"scan_id": "missing"}, 404, "scan_not_found"),
        ({"dish_id": "unknown_dish"}, 404, "dish_not_found"),
        ({"selected_portion": "huge"}, 422, "invalid_request"),
        ({"selected_toppings": ["them_trung_op_la"]}, 422, "invalid_topping"),
    ]
    for changes, status, code in cases:
        invalid = await client.post(f"{MEALS}/confirm", json={**confirm, **changes})
        assert invalid.status_code == status
        assert invalid.json()["error"]["code"] == code

    confirmation = {**confirm, "custom_calories": 0}
    results = await gather(*(client.post(f"{MEALS}/confirm", json=confirmation) for _ in range(2)))
    assert sorted(result.status_code for result in results) == [201, 409]
    saved = next(result.json() for result in results if result.status_code == 201)
    assert saved["confirmed_calories"] == 0
    assert saved["confirmed_macronutrients"]["protein_g"] == 32.0
    jev.check_photo_and_dish.assert_awaited_once()
    jev.portion_and_toppings.assert_awaited_once()
    vlm.analyze_meal_image.assert_not_awaited()


@pytest.mark.asyncio
async def test_expired_scan_cannot_be_rejected_or_confirmed(api, upload, monkeypatch, tmp_path):
    client, _, vlm = api
    clock = datetime(2026, 12, 18, 9)
    monkeypatch.setattr(meal_store, "utc_now", lambda: clock)
    scanned = await client.post(f"{MEALS}/scan", files=upload)
    assert scanned.status_code == 200
    scan_id = scanned.json()["scan_id"]
    image = tmp_path / "uploads" / f"{scan_id}.jpg"
    assert image.exists()
    clock += timedelta(minutes=settings.SCAN_SESSION_TTL_MINUTES)

    reject = await client.post(f"{MEALS}/scan/{scan_id}/reject", json={"rejected_dish_id": "pho_bo_tai"})
    confirm = await client.post(
        f"{MEALS}/confirm", json={"scan_id": scan_id, "dish_id": "pho_bo_tai", "dish_name": "Phở bò tái"},
    )
    for response in (reject, confirm):
        assert response.status_code == 404
        assert response.json()["error"]["code"] == "scan_not_found"
    assert not image.exists()
    vlm.analyze_meal_image.assert_not_awaited()


@pytest.mark.asyncio
async def test_scan_photo_and_confirmed_meal_survive_app_restarts(backend, upload, tmp_path):
    make_app, jev, vlm = backend
    first = make_app()
    async with first.router.lifespan_context(first), AsyncClient(
        transport=ASGITransport(app=first), base_url="http://test",
    ) as client:
        scanned = await client.post(f"{MEALS}/scan", files=upload)
        scan_id = scanned.json()["scan_id"]
        assert scanned.status_code == 200
        photo = jev.check_photo_and_dish.await_args.args[0]
    image_path = tmp_path / "uploads" / f"{scan_id}.jpg"
    assert image_path.read_bytes() == photo

    second = make_app()
    confirm = {
        "scan_id": scan_id, "dish_id": "com_tam_suon", "dish_name": "Cơm tấm sườn nướng",
        "selected_portion": "small", "selected_toppings": ["them_trung_op_la"], "user_note": "Bữa trưa",
    }
    async with second.router.lifespan_context(second), AsyncClient(
        transport=ASGITransport(app=second), base_url="http://test",
    ) as client:
        rejected = await client.post(f"{MEALS}/scan/{scan_id}/reject", json={"rejected_dish_id": "pho_bo_tai"})
        assert rejected.status_code == 200
        assert vlm.analyze_meal_image.await_args.args == (photo, "image/jpeg")

        saved = await client.post(f"{MEALS}/confirm", json=confirm)
        assert saved.status_code == 201
        assert saved.json()["confirmed_calories"] == 586
        assert not image_path.exists()

    third = make_app()
    async with third.router.lifespan_context(third), AsyncClient(
        transport=ASGITransport(app=third), base_url="http://test",
    ) as client:
        duplicate = await client.post(f"{MEALS}/confirm", json=confirm)
        assert duplicate.status_code == 409
        logged_at = datetime.fromisoformat(saved.json()["logged_at"])
        start = logged_at.replace(hour=0, minute=0, second=0, microsecond=0, tzinfo=UTC)
        end = start + timedelta(days=1)
        store = third.state.meals.store
        meals = await store.list_meals(start, end)
        assert len(meals) == 1
        meal = meals[0]
        assert (meal.meal_id, meal.user_note, meal.source) == (saved.json()["meal_id"], "Bữa trưa", "vlm")
        totals = await store.daily_totals(start, end)
        assert totals == meal_store.DailyTotals(1, 586, 28.9, 67.7, 21.4, 2.0)
        assert (await store.get_scan(scan_id)).rejected_dish_ids == ["pho_bo_tai"]


@pytest.mark.asyncio
async def test_late_reject_cannot_overwrite_confirmation(api, upload):
    client, _, vlm = api
    scanned = await client.post(f"{MEALS}/scan", files=upload)
    scan_id = scanned.json()["scan_id"]
    started, release = Event(), Event()

    async def slow_recognition(*args, **kwargs):
        started.set()
        await release.wait()
        return vlm.analyze_meal_image.return_value

    vlm.analyze_meal_image.side_effect = slow_recognition
    rescanning = create_task(client.post(
        f"{MEALS}/scan/{scan_id}/reject", json={"rejected_dish_id": "pho_bo_tai"},
    ))
    await started.wait()
    try:
        confirmed = await client.post(f"{MEALS}/confirm", json={
            "scan_id": scan_id, "dish_id": "pho_bo_tai", "dish_name": "Phở bò tái",
        })
        assert confirmed.status_code == 201
    finally:
        release.set()
        stale = await rescanning
    assert stale.status_code == 409
    assert stale.json()["error"]["code"] == "scan_confirmed"
