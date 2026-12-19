# Spec: Data contract (Pydantic v2 models)

- **Status:** Partially implemented. TASK-1.1 covers the VLM, nutrition, and API models.
  TASK-1.6 adds typed Jev decisions. TASK-1.7 adds the shared scan result and telemetry.
  TASK-2.2 adds the selection and result contracts for the resolver. TASK-2.3 exposes the scan,
  reject, and confirm payloads over HTTP. TASK-3.3 adds the catalogue review options and
  TASK-3.4 adds the journal, summary and catalogue read contracts.
- **Location:** `backend/app/models/schemas.py`
- **Tests:** `backend/tests/test_schemas.py`

## Purpose

Every boundary — model output, service-to-service, API request/response — is a Pydantic v2
model, so malformed data fails loudly at the edge instead of propagating.

## Enums (implemented)

| Enum | Values |
| --- | --- |
| `PortionSizeEnum` | `small` (0.8×), `standard` (1.0×), `large` (1.3×) |
| `DishTypeEnum` | `dry_dish`, `soup_dish`, `snack`, `drink` (`drink` not used by the catalogue) |
| `ViewAngleEnum` | `45_degree`, `90_degree`, `unknown` |

## Recognition models (implemented)

**`VLMMealAnalysis`** — structured VLM output (`extra="ignore"`):

| Field | Type | Notes |
| --- | --- | --- |
| `dish_id` | str (≥ 2 chars) | Normalized to lowercase/stripped. May be outside the catalogue (VLM is told to invent a snake_case ID for unknown dishes). |
| `dish_name` | str | Vietnamese name |
| `dish_type` | `DishTypeEnum` | |
| `detected_portion` | `PortionSizeEnum` | default `standard` |
| `view_angle` | `ViewAngleEnum` \| None | default `45_degree` |
| `confidence` | float 0.0–1.0 | rounded to 4 decimals; out-of-range rejected |
| `components` | list[`DetectedComponent`] | `name`, optional `estimated_gram` ≥ 0, optional `notes` |
| `modifiers_detected` | list[str] | intended to hold catalogue `topping_id`s; not enforced |
| `uncertainty_notes`, `raw_explanation` | str \| None | free text |

**`PhotoAndDish`** contains `photo` (`PhotoCheck`), `dish_id` (catalogue ID or `other`),
`dish_score`, `is_dish_confident`, and up to three `DishAlternative` entries with `dish_id`,
`dish_name`, and `score`. `PhotoCheck` carries `is_food`, `food_score`, `is_usable`, `score`
(probability of `usable`), and optional `issue` (`blurry`, `dark`, `not_food`, `multiple_dishes`).

**`PortionAndToppings`** contains `portion` (`PortionSizeEnum`), `portion_score`,
`topping_ids`, and `topping_scores` keyed by catalogue topping ID. Both Jev results include
`model` (the response's reported version, when available) and `latency_ms`. Scores are 0–1.

## Nutrition models (implemented)

- **`MacroNutrients`**: `protein_g`, `carbs_g`, `fat_g` (≥ 0), optional `fiber_g`; rounded to 1 decimal.
- **`CalorieRange`**: `min_kcal`, `nominal_kcal`, `max_kcal` (int ≥ 0), `tolerance_percentage`;
  `max_kcal` must be ≥ `nominal_kcal` and ≥ `min_kcal`.
- **`ToppingOption`**: `topping_id`, `name`, `additional_calories`, optional
  `additional_macronutrients`, `is_selected`.
- **`NutritionEstimation`**: `calories` (`CalorieRange`), `macronutrients`, `weight_gram`,
  `portion_applied`, `portion_multiplier` (> 0), `applied_toppings`.
- **`NutritionSelection`**: `dish_id`, `portion`, and `topping_ids` for a catalogue selection, or
  `unsupported_dish_name` for a name-only selection. `RecognitionResult` extends it with model
  metadata.
- **`NutritionResolution`**: optional `nutrition_estimation`, `available_toppings`, and the
  unsupported dish name and note when applicable.
- **`DishReviewOption`**: catalogue `dish_id`, `dish_name`, `dish_type`, `base_calories`,
  `base_macronutrients`, `portion_coefficients` (`small`, `standard`, `large`),
  `tolerance_percentage`, and `toppings`. Supplies the unscaled standard base and topping
  contributions for local review without reconstructing them from a rounded estimate.

## API models (implemented)

- **`ScanResponse`**: `scan_id`, scan `status`, `dish_id`, `dish_name`, `retake_reason`, `note`,
  `image_url`, `vlm_analysis`, `nutrition_estimation`, `available_toppings`, `processing_time_ms`,
  `provider_used`, and `review_options` (recognized dish and catalogue alternatives in order).
- **`ConfirmMealRequest`**: `scan_id`, `dish_id`, `dish_name`, `selected_portion`,
  `selected_toppings`, `user_note` (≤ 500 chars), `custom_calories` (0–5000).
- **`ConfirmMealResponse`**: `meal_id`, `logged_at` (ISO 8601), `dish_id`, `dish_name`,
  `portion`, `confirmed_calories`, `confirmed_macronutrients`, `applied_toppings`, `status`.
  `dish_id`, `portion`, and `confirmed_macronutrients` are null for an unsupported dish with a
  user calorie override.
- **`MealHistoryEntry`**: saved confirmation values plus `topping_names`, `calories_overridden`,
  and `user_note`. `logged_at` includes the UTC offset. Missing macros remain null.
- **`DailySummaryResponse`**: local `date`, IANA `timezone`, `meal_count`, `calories`,
  `macronutrients` (totals of known values), and `meals_without_macros`.
- **`DailyMealLogResponse`**: `meals` (ordered `MealHistoryEntry` list) and the summary for the
  same persisted rows.
- **`CatalogueDishSummary`**: catalogue dish ID, name, type and topping IDs/names.
- **`ApiErrorResponse`**: `error` with a stable `code` and a user-facing `message`.

## Jev-first recognition (ADR 0005)

- **`RecognitionResult`** (new, shared by Jev and VLM; input to the resolver):
  `source` (`jev` | `vlm`), `dish_id` (catalogue ID) **or** `unsupported_dish_name`,
  `portion`, `topping_ids` (catalogue IDs only), `dish_score` / `confidence`,
  `alternatives` (list of `{dish_id, dish_name, score}`, up to 3).
- **`ScanOutcome`** carries the result, optional retake issue or note, and routing telemetry.
- **`ScanResponse`** includes `source`, `alternatives`, `needs_retake`, and
  `unsupported_dish_name`. `nutrition_estimation` is null for unsupported dishes and retakes.
  `vlm_analysis` is present for supported VLM results.
- **`RejectDishRequest`** (HTTP input): `rejected_dish_id`.
- Converting `VLMMealAnalysis` → `RecognitionResult` keeps only `modifiers_detected` values that
  are valid `topping_id`s for the dish, and marks dishes outside the catalogue as unsupported.
