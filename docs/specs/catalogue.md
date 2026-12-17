# Spec: Dish catalogue (`nutrition_ref.json`)

- **Status:** Implemented (TASK-0.1; validated by TASK-0.3)
- **Location:** `backend/app/data/nutrition_ref.json`
- **Tests:** `backend/tests/test_nutrition_data.py`

## Purpose

The single source of nutrition truth. Everything that recognizes or calculates food uses it:
Jev's answer options, the VLM prompt's dish list, the nutrition resolver, and the topping list
on the confirmation screen. Models never produce calorie numbers; this file does.

The shared catalogue helper filters topping IDs to options for the selected dish and removes
repeated IDs in input order. Recognition and evaluation use the same filter.

## Structure

```text
{
  "version": ...,
  "metadata": {
    "total_dishes": 30,
    "categories": {"dry_dish": 15, "soup_dish": 12, "snack": 3},
    "source": "Viện Dinh Dưỡng Quốc Gia (Vietnam FCT) & NutriSync FCT Standardization 2026",
    "portion_guidelines": {"small": 0.8, "standard": 1.0, "large": 1.3},
    "tolerance_rules": {"dry_dish": 12.0, "soup_dish": 20.0, "snack": 12.0}
  },
  "dishes": [ <dish>, ... ]
}
```

Each dish:

| Field | Type | Meaning |
| --- | --- | --- |
| `dish_id` | string, snake_case, unique | Stable key used everywhere (e.g. `com_tam_suon`) |
| `dish_name` | string (Vietnamese) | Display name (e.g. "Cơm tấm sườn nướng") |
| `dish_type` | `dry_dish` \| `soup_dish` \| `snack` | Determines tolerance |
| `description` | string (Vietnamese) | Visual description; used to help models tell dishes apart |
| `tolerance_percentage` | number | ± range for the calorie estimate (12 or 20) |
| `base_portion` | object | `size` ("standard"), `weight_gram`, `calories`, `macronutrients` (`protein_g`, `carbs_g`, `fat_g`, `fiber_g`) for the standard portion **without toppings** |
| `portion_coefficients` | object | `small` 0.8, `standard` 1.0, `large` 1.3 |
| `toppings` | list (2–5 per dish) | `topping_id`, `name`, `additional_calories`, `additional_macronutrients` (P/C/F) |
| `standard_components` | list of strings | Visible components (e.g. "cơm tấm", "sườn nướng"); **no nutrition values** — informational only |

## Rules

- `dish_id` and `topping_id` values are snake_case, ASCII, unique (topping IDs unique within a
  dish), and never renamed once used (meal logs and the benchmark reference them).
- Calories and macros are non-negative; `base_portion` excludes toppings.
- Toppings are **added after** portion scaling (they are not multiplied by the coefficient) —
  see [nutrition-resolver](nutrition-resolver.md).
- Only `dish_id`, portion and toppings affect the calorie result; `standard_components` do not.

## Adding or changing a dish

1. ADR + plan (as for any change).
2. Add the dish object with all fields above; keep `metadata.total_dishes` and `categories`
   consistent.
3. `just test` — the data tests must pass.
4. Jev questions are generated from this file. Update the hand-written VLM dish list in
   `backend/app/core/prompts.py` too until it is generated
   (see [vlm-engine](vlm-engine.md#known-gaps)).
5. If the dish should be benchmarked, add labelled images to `evaluation/dataset/`.

## Planned extensions

- Optional per-dish/per-topping visual hints to improve Jev and VLM recognition.
- A log of unsupported dish names (from the "name only" path) to decide which dishes to add —
  stored by [persistence](persistence.md), not in this file.
