# Spec: Nutrition resolver (deterministic)

- **Status:** Planned (TASK-2.2)
- **Location:** `backend/app/services/nutrition_service.py`
- **Tests:** `backend/tests/test_nutrition_service.py`

## Role

Turn a recognition result (dish, portion, toppings) into a calorie range and macros using only
the [catalogue](catalogue.md). Pure function: same input → same output, no model calls. It does
not care whether the input came from Jev or the VLM.

## Input / output

- Input: `dish_id` (catalogue), `portion` (`small` | `standard` | `large`), `topping_ids`
  (subset of the dish's toppings) — or an unsupported dish name.
- Output: `NutritionEstimation` (see [data-contract](data-contract.md)) plus the dish's
  `available_toppings` (`ToppingOption` list with `is_selected`) for the confirmation screen.
  For unsupported dishes: no `NutritionEstimation`, status "chưa hỗ trợ tính calo".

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
- Rounding: calories to the nearest integer (`round`), macros to 1 decimal (enforced by
  `MacroNutrients`).

## Rules

- Unknown `dish_id` → treated as unsupported; never invent numbers.
- Unknown `topping_id` for the dish → ignored and logged (never added).
- Recalculation on the confirmation screen uses the same formula client-side or via the
  confirm endpoint — no model call.
- `custom_calories` in `ConfirmMealRequest` overrides the stored calories only, and is
  recorded as a user override.

## Tests

Every ground-truth sample reproduces its `true_calories` and macros exactly; portion
coefficients; topping not scaled; min/max per dish type; unknown dish/topping handling;
`max ≥ nominal ≥ min`.
