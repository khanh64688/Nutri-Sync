"""Offline coverage for the scan pipeline's routing rules."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.app.models.schemas import (
    DishAlternative, PhotoAndDish, PhotoCheck, PortionAndToppings, TokenUsage, VLMMealAnalysis,
)
from backend.app.services.jev_service import JevServiceError
from backend.app.services.scan_pipeline import ScanPipeline, ScanPipelineError
from backend.app.services.vlm_engine import VLMEngineError, VLMInferenceResult

PHOTO = b"prepared image"
MIME = "image/jpeg"


@pytest.fixture
def dependencies():
    choice = PhotoAndDish(
        photo=PhotoCheck(is_food=True, food_score=0.95, is_usable=True, score=0.8),
        dish_id="pho_bo_tai", dish_score=0.70, is_dish_confident=True,
        alternatives=[DishAlternative(dish_id="pho_ga", dish_name="Phở gà", score=0.2)],
        model="jev-test", latency_ms=25,
        usage=TokenUsage(input_tokens=9, output_tokens=2),
    )
    details = PortionAndToppings(
        portion="large", portion_score=0.8,
        topping_ids=["them_trung_tran", "unknown", "them_trung_tran"],
        topping_scores={"them_trung_tran": 0.8}, model="jev-test", latency_ms=13,
    )
    analysis = VLMMealAnalysis(
        dish_id="pho_bo_tai", dish_name="Phở bò tái", dish_type="soup_dish",
        detected_portion="small", confidence=0.87,
        modifiers_detected=["them_trung_tran", "unknown", "them_trung_tran"],
    )
    jev = SimpleNamespace(
        check_photo_and_dish=AsyncMock(return_value=choice),
        portion_and_toppings=AsyncMock(return_value=details), aclose=AsyncMock(),
    )
    vlm = SimpleNamespace(analyze_meal_image=AsyncMock(return_value=VLMInferenceResult(
        analysis=analysis, provider_used="test:vlm", latency_ms=42, is_fallback=True,
        usage=TokenUsage(input_tokens=10, output_tokens=3),
    )))
    return jev, vlm


@pytest.mark.asyncio
async def test_confident_dish_includes_filtered_details_and_alternatives(dependencies):
    jev, vlm = dependencies
    pipeline = ScanPipeline(jev=jev, engine=vlm, jev_enabled=True)
    outcome = await pipeline.scan(PHOTO, MIME)
    assert outcome.status == "recognized"
    assert outcome.recognition.source == "jev"
    assert outcome.recognition.portion == "large"
    assert outcome.recognition.topping_ids == ["them_trung_tran"]
    assert [alt.dish_id for alt in outcome.recognition.alternatives] == ["pho_ga"]
    assert outcome.telemetry.reason == "jev_confident"
    assert outcome.telemetry.jev_dish_score == 0.70
    assert [stage.name for stage in outcome.telemetry.stages] == ["jev_photo", "jev_details"]
    assert outcome.telemetry.stages[0].usage.input_tokens == 9
    vlm.analyze_meal_image.assert_not_called()
    await pipeline.aclose()
    jev.aclose.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("is_food", [False, True])
async def test_retake_and_force_use_photo(dependencies, is_food):
    jev, vlm = dependencies
    photo = jev.check_photo_and_dish.return_value.photo
    photo.is_food = is_food
    photo.is_usable = False
    photo.issue = "blurry" if is_food else "not_food"
    pipeline = ScanPipeline(jev=jev, engine=vlm, jev_enabled=True)
    retake = await pipeline.scan(PHOTO, MIME)
    assert retake.status == "needs_retake"
    assert retake.recognition is None
    assert retake.telemetry.photo.issue == photo.issue
    jev.portion_and_toppings.assert_not_called()
    vlm.analyze_meal_image.assert_not_called()

    forced = await pipeline.scan(PHOTO, MIME, force_use_photo=True)
    assert forced.recognition.source == "jev"
    jev.portion_and_toppings.assert_awaited_once()


@pytest.mark.asyncio
@pytest.mark.parametrize("reason", ["vlm_only", "jev_other", "jev_low_score", "jev_photo_error", "jev_details_error"])
async def test_vlm_route_preserves_reason_and_usage(dependencies, reason):
    jev, vlm = dependencies
    choice = jev.check_photo_and_dish.return_value
    if reason == "jev_other":
        choice.dish_id = "other"
    elif reason == "jev_low_score":
        choice.is_dish_confident = False
    elif reason == "jev_photo_error":
        jev.check_photo_and_dish.side_effect = JevServiceError("provider failed")
    elif reason == "jev_details_error":
        jev.portion_and_toppings.side_effect = TimeoutError()

    pipeline = ScanPipeline(jev=jev, engine=vlm, jev_enabled=reason != "vlm_only")
    outcome = await pipeline.scan(PHOTO, MIME)
    assert outcome.recognition.source == "vlm"
    assert outcome.recognition.topping_ids == ["them_trung_tran"]
    assert outcome.recognition.portion == "small"
    assert outcome.telemetry.reason == reason
    assert outcome.telemetry.provider_used == "test:vlm"
    assert outcome.telemetry.vlm_fallback
    assert outcome.telemetry.stages[-1].usage.output_tokens == 3
    if reason == "vlm_only":
        jev.check_photo_and_dish.assert_not_called()
    elif reason.endswith("_error"):
        assert not outcome.telemetry.stages[-2].ok
    vlm.analyze_meal_image.assert_awaited_once()


@pytest.mark.asyncio
async def test_unsupported_name_only_and_vlm_failure(dependencies, caplog):
    jev, vlm = dependencies
    pipeline = ScanPipeline(jev=jev, engine=vlm, jev_enabled=False)
    analysis = vlm.analyze_meal_image.return_value.analysis
    analysis.dish_id = "unlisted"
    analysis.dish_name = "Món chưa có"
    with caplog.at_level("INFO"):
        outcome = await pipeline.scan(PHOTO, MIME)
    assert "Món chưa có" in caplog.text
    assert outcome.status == "unsupported"
    assert outcome.recognition.unsupported_dish_name == "Món chưa có"
    assert outcome.recognition.dish_id is None
    assert outcome.recognition.portion is None
    assert not outcome.recognition.topping_ids

    vlm.analyze_meal_image.side_effect = VLMEngineError("upstream error")
    with pytest.raises(ScanPipelineError) as error:
        await pipeline.scan(PHOTO, MIME)
    assert error.value.telemetry.reason == "vlm_only"
    assert not error.value.telemetry.stages[0].ok
    assert "upstream error" not in str(error.value)


@pytest.mark.asyncio
async def test_rescan_with_rejected_dish_context(dependencies):
    jev, vlm = dependencies
    pipeline = ScanPipeline(jev=jev, engine=vlm, jev_enabled=True)
    outcome = await pipeline.rescan_after_reject(PHOTO, MIME, "pho_bo_tai")
    assert outcome.status == "uncertain"
    assert outcome.recognition is None
    assert outcome.note
    assert outcome.telemetry.reason == "user_rejected"
    assert "pho_bo_tai" in vlm.analyze_meal_image.call_args.kwargs["context_notes"]
    jev.check_photo_and_dish.assert_not_called()
    vlm.analyze_meal_image.return_value.analysis.dish_id = "pho_ga"
    result = await pipeline.rescan_after_reject(PHOTO, MIME, "pho_bo_tai")
    assert result.recognition.dish_id == "pho_ga"
