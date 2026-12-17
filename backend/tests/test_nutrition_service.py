"""Verify catalogue nutrition and portion corrections at the resolver boundary."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.app.data.catalogue import load_catalogue
from backend.app.models.schemas import MacroNutrients, NutritionSelection, PortionSizeEnum, VLMMealAnalysis
from backend.app.services.nutrition_service import resolve_nutrition
from backend.app.services.scan_pipeline import ScanPipeline
from backend.app.services.vlm_engine import VLMEngine
from evaluation.scripts.common import load_ground_truth


@pytest.mark.asyncio
async def test_correcting_a_scan_to_small_recalculates_nutrition_without_another_model_call():
    analysis = VLMMealAnalysis(
        dish_id="com_tam_suon",
        dish_name="Cơm tấm sườn nướng",
        dish_type="dry_dish",
        detected_portion="standard",
        modifiers_detected=["them_trung_op_la"],
        confidence=0.9,
    )
    analyze = AsyncMock(return_value=(analysis, None))
    primary = SimpleNamespace(provider_id="test:vlm", analyze_image_with_usage=analyze)
    engine = VLMEngine(primary_provider=primary, fallback_enabled=False)
    pipeline = ScanPipeline(engine=engine, jev_enabled=False)

    scan = await pipeline.scan(b"prepared image", "image/jpeg")
    assert scan.status == "recognized"
    assert scan.recognition is not None
    standard = resolve_nutrition(scan.recognition)
    small = resolve_nutrition(scan.recognition, selected_portion=PortionSizeEnum.small)

    assert standard.nutrition_estimation is not None
    assert small.nutrition_estimation is not None
    before = standard.nutrition_estimation
    after = small.nutrition_estimation
    assert (before.calories.min_kcal, before.calories.nominal_kcal, before.calories.max_kcal) == (625, 710, 795)
    assert (after.calories.min_kcal, after.calories.nominal_kcal, after.calories.max_kcal) == (516, 586, 656)
    assert before.macronutrients == MacroNutrients(protein_g=34.5, carbs_g=84.5, fat_g=25.0, fiber_g=2.5)
    assert after.macronutrients == MacroNutrients(protein_g=28.9, carbs_g=67.7, fat_g=21.4, fiber_g=2.0)
    assert (before.weight_gram, after.weight_gram) == (450, 360)
    assert before.applied_toppings == after.applied_toppings == ["them_trung_op_la"]
    assert standard.available_toppings == small.available_toppings
    assert after.portion_applied == PortionSizeEnum.small
    assert after.portion_multiplier == 0.8
    assert scan.recognition.portion == PortionSizeEnum.standard
    analyze.assert_awaited_once()


def test_resolver_matches_catalogue_based_benchmark_labels():
    catalogue = load_catalogue()
    for sample in load_ground_truth().values():
        selection = NutritionSelection(
            dish_id=sample["true_dish_id"],
            portion=sample["true_portion"],
            topping_ids=sample["true_toppings"],
        )
        estimate = resolve_nutrition(selection, catalogue=catalogue).nutrition_estimation
        assert estimate is not None, sample["sample_id"]
        calories = estimate.calories
        assert calories.nominal_kcal == sample["true_calories"], sample["sample_id"]
        assert calories.min_kcal <= calories.nominal_kcal <= calories.max_kcal, sample["sample_id"]
        assert estimate.macronutrients.model_dump(exclude={"fiber_g"}) == sample["true_macronutrients"], sample["sample_id"]


def test_soup_uses_its_catalogue_tolerance():
    selection = NutritionSelection(dish_id="pho_bo_tai", portion="small", topping_ids=["them_trung_tran"])
    estimate = resolve_nutrition(selection).nutrition_estimation
    assert estimate is not None
    calories = estimate.calories
    assert calories.tolerance_percentage == 20
    assert (calories.min_kcal, calories.nominal_kcal, calories.max_kcal) == (386, 483, 580)


def test_only_applies_each_topping_valid_for_the_dish_once(caplog):
    selection = NutritionSelection(
        dish_id="com_tam_suon", portion="standard",
        topping_ids=["them_bi", "them_trung_op_la", "them_trung_tran", "them_trung_op_la"],
    )
    result = resolve_nutrition(selection)
    assert result.nutrition_estimation is not None
    assert result.nutrition_estimation.calories.nominal_kcal == 790
    assert result.nutrition_estimation.applied_toppings == ["them_bi", "them_trung_op_la"]
    assert [topping.topping_id for topping in result.available_toppings if topping.is_selected] == [
        "them_trung_op_la", "them_bi",
    ]
    assert {topping.topping_id for topping in result.available_toppings if not topping.is_selected} == {
        "them_cha_trung", "them_mo_hanh",
    }
    assert "them_trung_tran" in caplog.text


@pytest.mark.parametrize("selection", [
    NutritionSelection(unsupported_dish_name="Món chưa có"),
    NutritionSelection(dish_id="unknown_dish", portion="small"),
])
def test_unsupported_dish_has_no_nutrition_or_toppings(selection):
    result = resolve_nutrition(selection)
    assert result.unsupported_dish_name == selection.unsupported_dish_name
    assert result.note == "Chưa hỗ trợ tính calo."
    assert result.nutrition_estimation is None
    assert result.available_toppings == []
