"""Unit tests for Pydantic v2 schemas and data contracts.

Validates:
- PortionSizeEnum, DishTypeEnum, ViewAngleEnum
- DetectedComponent
- VLMMealAnalysis (confidence bounds [0.0, 1.0], snake_case dish_id, json schema)
- MacroNutrients and CalorieRange
- ScanResponse and ConfirmMealRequest
- Serialization and deserialization safety

Phase: 1 (Sprint 2 - TASK-1.1)
"""

import json
import pytest
from pydantic import ValidationError

from backend.app.models.schemas import (
    CalorieRange,
    ConfirmMealRequest,
    ConfirmMealResponse,
    DetectedComponent,
    DishTypeEnum,
    MacroNutrients,
    NutritionEstimation,
    PortionSizeEnum,
    ScanResponse,
    ToppingOption,
    ViewAngleEnum,
    VLMMealAnalysis,
)


class TestEnums:
    """Validate enumeration values and membership."""

    def test_portion_size_enum(self):
        assert PortionSizeEnum.small == "small"
        assert PortionSizeEnum.standard == "standard"
        assert PortionSizeEnum.large == "large"
        assert len(PortionSizeEnum) == 3

    def test_dish_type_enum(self):
        assert DishTypeEnum.dry_dish == "dry_dish"
        assert DishTypeEnum.soup_dish == "soup_dish"
        assert DishTypeEnum.snack == "snack"
        assert DishTypeEnum.drink == "drink"

    def test_view_angle_enum(self):
        assert ViewAngleEnum.deg_45 == "45_degree"
        assert ViewAngleEnum.deg_90 == "90_degree"


class TestVLMMealAnalysis:
    """Validate VLM structured output schema and bounds."""

    def test_valid_vlm_analysis(self):
        data = {
            "dish_id": "com_tam_suon",
            "dish_name": "Cơm tấm sườn nướng",
            "dish_type": "dry_dish",
            "detected_portion": "standard",
            "view_angle": "45_degree",
            "confidence": 0.9456,
            "components": [
                {"name": "cơm tấm", "estimated_gram": 200},
                {"name": "sườn nướng", "estimated_gram": 130},
            ],
            "modifiers_detected": ["them_trung_op_la"],
            "uncertainty_notes": "Sườn có chút mỡ viền",
            "raw_explanation": "Thấy sườn cốt lết và trứng ốp la",
        }
        analysis = VLMMealAnalysis(**data)
        assert analysis.dish_id == "com_tam_suon"
        assert analysis.dish_name == "Cơm tấm sườn nướng"
        assert analysis.dish_type == DishTypeEnum.dry_dish
        assert analysis.detected_portion == PortionSizeEnum.standard
        assert analysis.confidence == 0.9456
        assert len(analysis.components) == 2
        assert analysis.modifiers_detected == ["them_trung_op_la"]

    def test_confidence_validation_bounds(self):
        """Confidence must be between 0.0 and 1.0."""
        # 0.0 and 1.0 are valid boundary values
        a0 = VLMMealAnalysis(
            dish_id="pho_bo",
            dish_name="Phở bò",
            dish_type=DishTypeEnum.soup_dish,
            confidence=0.0,
        )
        assert a0.confidence == 0.0

        a1 = VLMMealAnalysis(
            dish_id="pho_bo",
            dish_name="Phở bò",
            dish_type=DishTypeEnum.soup_dish,
            confidence=1.0,
        )
        assert a1.confidence == 1.0

        # Negative confidence must fail
        with pytest.raises(ValidationError):
            VLMMealAnalysis(
                dish_id="pho_bo",
                dish_name="Phở bò",
                dish_type=DishTypeEnum.soup_dish,
                confidence=-0.05,
            )

        # Confidence > 1.0 must fail
        with pytest.raises(ValidationError):
            VLMMealAnalysis(
                dish_id="pho_bo",
                dish_name="Phở bò",
                dish_type=DishTypeEnum.soup_dish,
                confidence=1.05,
            )

    def test_dish_id_normalization(self):
        analysis = VLMMealAnalysis(
            dish_id="  BUN_BO_HUE  ",
            dish_name="Bún bò Huế",
            dish_type=DishTypeEnum.soup_dish,
            confidence=0.88,
        )
        assert analysis.dish_id == "bun_bo_hue"

    def test_json_schema_generation(self):
        """Verify model_json_schema() can be used for Gemini Structured Output."""
        schema = VLMMealAnalysis.model_json_schema()
        assert schema["type"] == "object"
        assert "dish_id" in schema["properties"]
        assert "confidence" in schema["properties"]
        assert "components" in schema["properties"]


class TestNutritionalModels:
    """Validate MacroNutrients, CalorieRange, and NutritionEstimation."""

    def test_macronutrients_rounding_and_types(self):
        macros = MacroNutrients(protein_g=34.56, carbs_g=82.12, fat_g=25.04, fiber_g=3.21)
        assert macros.protein_g == 34.6
        assert macros.carbs_g == 82.1
        assert macros.fat_g == 25.0
        assert macros.fiber_g == 3.2

    def test_calorie_range_validation(self):
        cr = CalorieRange(min_kcal=546, nominal_kcal=620, max_kcal=694, tolerance_percentage=12.0)
        assert cr.min_kcal == 546
        assert cr.nominal_kcal == 620
        assert cr.max_kcal == 694

    def test_calorie_range_invalid_bounds(self):
        with pytest.raises(ValidationError):
            # max_kcal < nominal_kcal
            CalorieRange(min_kcal=500, nominal_kcal=600, max_kcal=550, tolerance_percentage=12.0)


class TestApiContracts:
    """Validate ScanResponse and ConfirmMealRequest models."""

    def test_scan_response_serialization(self):
        response = ScanResponse(
            scan_id="scan-12345",
            vlm_analysis=VLMMealAnalysis(
                dish_id="com_tam_suon",
                dish_name="Cơm tấm sườn nướng",
                dish_type=DishTypeEnum.dry_dish,
                confidence=0.92,
            ),
            nutrition_estimation=NutritionEstimation(
                calories=CalorieRange(
                    min_kcal=546, nominal_kcal=620, max_kcal=694, tolerance_percentage=12.0
                ),
                macronutrients=MacroNutrients(protein_g=28.0, carbs_g=84.0, fat_g=18.0),
                weight_gram=450,
                portion_applied=PortionSizeEnum.standard,
                portion_multiplier=1.0,
                applied_toppings=[],
            ),
            available_toppings=[
                ToppingOption(
                    topping_id="them_trung_op_la",
                    name="Trứng ốp la",
                    additional_calories=90,
                    is_selected=False,
                )
            ],
            processing_time_ms=2100.5,
            provider_used="gemini-2.5-flash",
        )

        json_str = response.model_dump_json()
        data = json.loads(json_str)
        assert data["scan_id"] == "scan-12345"
        assert data["vlm_analysis"]["dish_id"] == "com_tam_suon"
        assert data["nutrition_estimation"]["calories"]["nominal_kcal"] == 620
        assert len(data["available_toppings"]) == 1

    def test_confirm_meal_request_and_response(self):
        req = ConfirmMealRequest(
            scan_id="scan-12345",
            dish_id="com_tam_suon",
            dish_name="Cơm tấm sườn nướng",
            selected_portion=PortionSizeEnum.large,
            selected_toppings=["them_trung_op_la"],
            user_note="Ăn ít cơm",
        )
        assert req.selected_portion == PortionSizeEnum.large
        assert req.selected_toppings == ["them_trung_op_la"]

        resp = ConfirmMealResponse(
            meal_id="meal-999",
            logged_at="2026-11-06T12:00:00Z",
            dish_id=req.dish_id,
            dish_name=req.dish_name,
            portion=req.selected_portion,
            confirmed_calories=896,
            confirmed_macronutrients=MacroNutrients(protein_g=42.0, carbs_g=110.0, fat_g=30.0),
            applied_toppings=req.selected_toppings,
        )
        assert resp.confirmed_calories == 896
        assert resp.status == "confirmed"

