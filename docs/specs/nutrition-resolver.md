# Spec: Nutrition resolver (deterministic)

- **Status:** Implemented (TASK-2.2)
- **Location:** `backend/app/services/nutrition_service.py`
- **Tests:** `backend/tests/test_nutrition_service.py`

## Role

Turn a recognition result (dish, portion, toppings) into a calorie range and macros using only
the [catalogue](catalogue.md). Pure function: same input → same output, no model calls. It does
not care whether the input came from Jev or the VLM.

## Input / output

- `resolve_nutrition` accepts a `NutritionSelection` (dish ID, portion, and topping IDs, or an
  unsupported dish name). `RecognitionResult` includes this selection and can be passed directly.
- Optional `selected_portion` replaces the recognized portion for this calculation. The original
  selection remains available to the caller.
- `NutritionResolution` contains `nutrition_estimation` and `available_toppings` in catalogue
  order, with `is_selected` indicating the toppings applied. For unsupported dishes, it carries
  the name when available, the note `Chưa hỗ trợ tính calo.`, and a null estimate.

## Formula

Verified against all 60 samples in `ground_truth.json` (calories and macros):

```text
coef        = dish.portion_coefficients[portion]          # 0.8 / 1.0 / 1.3
nominal     = dish.base_portion.calories × coef + Σ topping.additional_calories
macro_x     = dish.base_portion.macronutrients.x × coef + Σ topping.additional_macronutrients.x
              (x = protein_g, carbs_g, fat_g; fiber_g = base × coef, toppings add none)
tolerance   = dish.tolerance_percentage                    # 12 (dry, snack) or 20 (soup)
min         = nominal × (1 − tolerance/100)
max         = nominal × (1 + tolerance/100)
weight_gram = dish.base_portion.weight_gram × coef
```

- Toppings are **not** scaled by the portion coefficient.
- Rounding: compute the range from the unrounded nominal calories, then round each endpoint and
  the weight to the nearest integer (`round`). Round final macros to one decimal through
  `MacroNutrients`.

## Rules

- Unknown `dish_id` → treated as unsupported; never invent numbers.
- Unknown `topping_id` for the dish → ignored and logged (never added).
- Apply each valid topping ID once, preserving the first selection order in `applied_toppings`.
- The confirm endpoint calls this resolver using the confirmed portion and toppings.
  `custom_calories` affects the saved calorie value only.
- The meal review screen uses the same formula and catalogue inputs supplied in `review_options`
  to preview edits locally. The confirmed server calculation remains authoritative.

## Tests

Verify all 60 catalogue-based reference labels, tolerance ranges, topping filtering, and the
name-only result for unsupported dishes. Verify that changing a scan's portion from standard to
small recalculates the estimate and leaves the provider call count at one.
`npm run test:review` in `frontend/` compares the client calculation against the server resolver
for all 1,056 portion and topping combinations across the 30 catalogue dishes.
