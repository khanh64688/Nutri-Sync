"""Offline tests for the backend's TypeSafe Jev adapter."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from typesafe_sdk import ChoiceAnswer, NoulAnswer

from backend.app.core.config import settings
from backend.app.data.catalogue import load_catalogue
from backend.app.models.schemas import PhotoAndDish
from backend.app.services import jev_service
from backend.app.services.jev_service import JevClient, JevService, JevServiceError


@pytest.fixture(autouse=True)
def set_recognition_cutoffs(monkeypatch):
    monkeypatch.setattr(settings, "JEV_DISH_MIN_SCORE", 0.70)
    monkeypatch.setattr(settings, "JEV_IMAGE_MIN_SCORE", 0.05)


def _photo_response(dish="pho_bo_tai", confidence=0.70, food=0.5, usable=0.05):
    return SimpleNamespace(
        model="jev-1.14.0",
        usage=SimpleNamespace(input_tokens=105, output_tokens=12),
        nouls={"is_food": NoulAnswer(noul=food)},
        choices={
            "photo_quality": ChoiceAnswer(
                choice="blurry", confidence=1 - usable,
                probabilities={"usable": usable, "blurry": 1 - usable},
            ),
            "dish": ChoiceAnswer(
                choice=dish, confidence=confidence,
                probabilities={
                    "pho_bo_tai": 0.70, "other": 0.12, "pho_ga": 0.03,
                    "bun_bo_hue": 0.05, "pho_bo_chin": 0.09, "mi_quang": 0.01,
                },
            ),
        },
    )


@pytest.mark.asyncio
async def test_photo_and_dish_uses_catalogue_and_ranks_alternatives():
    catalogue = load_catalogue()
    sdk = SimpleNamespace(system_one=AsyncMock(return_value=_photo_response()))
    service = JevService(catalogue, client=JevClient("test-key", "jev-latest", 2, client=sdk))

    result = await service.check_photo_and_dish(b"photo", "image/jpeg")

    assert isinstance(result, PhotoAndDish)
    assert result.dish_id == "pho_bo_tai"
    assert result.dish_score == 0.70
    assert result.is_dish_confident
    assert result.photo.is_food and result.photo.is_usable
    assert result.photo.score == 0.05
    assert result.photo.issue is None
    assert [(item.dish_id, item.score) for item in result.alternatives] == [
        ("pho_bo_chin", 0.09), ("bun_bo_hue", 0.05), ("pho_ga", 0.03),
    ]
    assert result.model == "jev-1.14.0"
    assert result.usage.input_tokens == 105
    assert result.usage.output_tokens == 12
    sdk.system_one.assert_awaited_once()
    request = sdk.system_one.call_args.kwargs
    assert set(request["questions"]["dish"].criteria) == set(catalogue) | {"other"}
    assert bytes(request["state"]["photo"].data) == b"photo"
    assert request["extra_headers"] == {"TypeSafe-Danger-Zone-Images": "true"}


@pytest.mark.asyncio
async def test_portion_and_toppings_uses_only_the_selected_dish():
    catalogue = load_catalogue()
    dish = catalogue["com_tam_suon_bi_cha"]
    topping_scores = {
        item["topping_id"]: 0.5 if item["topping_id"] == "them_suon" else 0.49
        for item in dish["toppings"]
    }
    response = SimpleNamespace(
        model="jev-1.14.0",
        nouls={f"topping__{key}": NoulAnswer(noul=value) for key, value in topping_scores.items()},
        choices={"portion": ChoiceAnswer(choice="large", confidence=0.8, probabilities={"large": 0.8})},
    )
    sdk = SimpleNamespace(system_one=AsyncMock(return_value=response))
    service = JevService(catalogue, client=JevClient("test-key", "jev-latest", 2, client=sdk))

    result = await service.portion_and_toppings(b"photo", "image/png", "com_tam_suon_bi_cha")

    assert result.portion == "large"
    assert result.portion_score == 0.8
    assert result.topping_ids == ["them_suon"]
    assert result.topping_scores == topping_scores
    assert result.usage is None
    sdk.system_one.assert_awaited_once()
    questions = sdk.system_one.call_args.kwargs["questions"]
    assert set(questions) == {"portion", *response.nouls}
    assert set(questions["portion"].criteria) == {"small", "standard", "large"}
    assert f"{dish['base_portion']['weight_gram']} g" in questions["portion"].instructions


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("dish", "confidence", "food", "usable", "expected_issue"),
    [
        ("pho_bo_tai", 0.69, 0.5, 0.04, "blurry"),
        ("pho_bo_tai", 0.69, 0.49, 0.95, "not_food"),
        ("other", 0.95, 0.99, 0.95, None),
    ],
)
async def test_photo_and_dish_flags_uncertain_results(dish, confidence, food, usable, expected_issue):
    response = _photo_response(dish, confidence, food, usable)
    sdk = SimpleNamespace(system_one=AsyncMock(return_value=response))
    service = JevService(client=JevClient("test-key", "jev-latest", 2, client=sdk))

    result = await service.check_photo_and_dish(b"photo", "image/jpeg")

    assert result.dish_id == dish and not result.is_dish_confident
    assert result.photo.is_usable == (expected_issue is None)
    assert result.photo.issue == expected_issue


@pytest.mark.asyncio
async def test_rejects_unknown_jev_dish_and_unrequested_detail_dish():
    sdk = SimpleNamespace(system_one=AsyncMock(return_value=_photo_response(dish="pizza")))
    service = JevService(client=JevClient("test-key", "jev-latest", 2, client=sdk))

    with pytest.raises(JevServiceError, match="not in the catalogue"):
        await service.check_photo_and_dish(b"photo", "image/jpeg")
    with pytest.raises(JevServiceError, match="requires a catalogue dish"):
        await service.portion_and_toppings(b"photo", "image/jpeg", "other")
    sdk.system_one.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("bad_portion", ["extra_large", "large"])
async def test_rejects_invalid_portion_or_missing_topping(bad_portion):
    response = SimpleNamespace(
        model="jev-1.14.0",
        nouls={},
        choices={"portion": ChoiceAnswer(choice=bad_portion, confidence=0.8, probabilities={bad_portion: 0.8})},
    )
    sdk = SimpleNamespace(system_one=AsyncMock(return_value=response))
    service = JevService(client=JevClient("test-key", "jev-latest", 2, client=sdk))

    message = "not an option" if bad_portion == "extra_large" else "no answer for 'topping__"
    with pytest.raises(JevServiceError, match=message):
        await service.portion_and_toppings(b"photo", "image/jpeg", "com_tam_suon")


@pytest.mark.asyncio
async def test_rejects_webp_before_sending_a_request():
    sdk = SimpleNamespace(system_one=AsyncMock())
    service = JevService(client=JevClient("test-key", "jev-latest", 2, client=sdk))

    with pytest.raises(JevServiceError, match="JPEG or PNG"):
        await service.check_photo_and_dish(b"photo", "image/webp")

    sdk.system_one.assert_not_awaited()


@pytest.mark.asyncio
async def test_enforces_total_deadline_and_wraps_sdk_error():
    async def stalled_request(**kwargs):
        await asyncio.Event().wait()

    sdk = SimpleNamespace(system_one=AsyncMock(side_effect=stalled_request))
    service = JevService(client=JevClient("test-key", "jev-latest", 0.01, client=sdk))

    with pytest.raises(JevServiceError, match="timed out"):
        await asyncio.wait_for(service.check_photo_and_dish(b"photo", "image/jpeg"), timeout=1)
    sdk.system_one.assert_awaited_once()

    sdk.system_one.side_effect = RuntimeError("private SDK details")
    with pytest.raises(JevServiceError, match=r"^Jev request failed \(RuntimeError\)\.$"):
        await service.portion_and_toppings(b"photo", "image/jpeg", "pho_bo_tai")


@pytest.mark.asyncio
async def test_default_service_uses_settings_and_closes_client(monkeypatch, caplog):
    sdk = SimpleNamespace(system_one=AsyncMock(return_value=_photo_response()), aclose=AsyncMock())
    monkeypatch.setattr(settings, "TYPESAFE_API_KEY", "test-key")
    monkeypatch.setattr(settings, "JEV_MODEL", "jev-preview")
    monkeypatch.setattr(settings, "JEV_TIMEOUT_SECONDS", 1.5)

    def make_sdk(*, api_key, model, timeout, retry):
        assert (api_key, model, timeout, retry.max_retries) == ("test-key", "jev-preview", 1.5, 0)
        return sdk

    monkeypatch.setattr(jev_service, "AsyncTypeSafeClient", make_sdk)
    service = JevService()
    with caplog.at_level("INFO", logger="nutrisync.jev_service"):
        await service.check_photo_and_dish(b"photo", "image/jpeg")
    await service.aclose()

    assert sdk.system_one.call_args.kwargs["model"] == "jev-preview"
    assert "model=jev-1.14.0" in caplog.text
    sdk.aclose.assert_awaited_once()
