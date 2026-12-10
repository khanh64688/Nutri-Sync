"""Unit tests for Vietnamese Food Vision Prompts & Few-Shot Templates.

Validates:
- System prompt contains required instructions and 30 dish IDs
- Few-shot examples strictly conform to VLMMealAnalysis Pydantic schema
- User prompt generation and contextual helpers

Phase: 1 (Sprint 2 - TASK-1.2)
"""

import json
import pytest

from backend.app.core.prompts import (
    FEW_SHOT_EXAMPLES,
    VIETNAMESE_FOOD_VISION_SYSTEM_PROMPT,
    get_few_shot_prompt_text,
    get_system_prompt,
    get_user_prompt,
)
from backend.app.models.schemas import VLMMealAnalysis


class TestPrompts:
    """Validate prompt completeness, dish coverage, and schema conformity."""

    def test_system_prompt_non_empty(self):
        prompt = get_system_prompt()
        assert len(prompt) > 500
        assert "NutriSync" in prompt
        assert "30 MÓN ĂN CHUẨN" in prompt

    def test_system_prompt_covers_all_30_dishes(self):
        """Ensure all 30 dish_ids from nutrition_ref.json are cited in the prompt."""
        from pathlib import Path
        ref_path = Path(__file__).resolve().parent.parent / "app" / "data" / "nutrition_ref.json"
        with open(ref_path, "r", encoding="utf-8") as f:
            ref_data = json.load(f)

        prompt = get_system_prompt()
        for dish in ref_data["dishes"]:
            dish_id = dish["dish_id"]
            assert f"`{dish_id}`" in prompt, f"dish_id '{dish_id}' missing in system prompt"

    def test_system_prompt_contains_critical_distinctions(self):
        """Prompt must instruct VLM on easily confused dishes and invisible calories."""
        prompt = get_system_prompt()
        assert "bun_cha_ha_noi" in prompt and "bun_thit_nuong" in prompt
        assert "pho_bo_tai" in prompt and "pho_bo_chin" in prompt
        assert "com_tam_suon" in prompt and "com_tam_suon_bi_cha" in prompt
        assert "them_mo_hanh" in prompt
        assert "them_top_mo" in prompt
        assert "dry_dish" in prompt and "soup_dish" in prompt

    def test_few_shot_examples_conform_to_schema(self):
        """Every few-shot example must parse into VLMMealAnalysis without error."""
        assert len(FEW_SHOT_EXAMPLES) >= 3
        for ex in FEW_SHOT_EXAMPLES:
            expected = ex["expected_output"]
            # Validate against Pydantic schema
            parsed = VLMMealAnalysis(**expected)
            assert parsed.dish_id == expected["dish_id"]
            assert parsed.confidence >= 0.90
            assert len(parsed.components) > 0

    def test_get_few_shot_prompt_text(self):
        text = get_few_shot_prompt_text()
        assert "VÍ DỤ MẪU" in text
        assert "```json" in text
        assert "com_tam_suon_bi_cha" in text

    def test_get_user_prompt(self):
        default_prompt = get_user_prompt()
        assert "VLMMealAnalysis" in default_prompt

        custom_prompt = get_user_prompt(context_notes="Chụp tại quán phở Thìn Lò Đúc")
        assert "Chụp tại quán phở Thìn Lò Đúc" in custom_prompt

