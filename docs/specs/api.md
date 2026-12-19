# Spec: HTTP API (FastAPI)

- **Status:** Scan, reject, confirm, catalogue review options and daily journal reads implemented
  (TASK-2.3, TASK-2.4, TASK-3.3 and TASK-3.4).
- **Location:** `backend/app/api/endpoints/meals.py`, `backend/app/api/endpoints/journal.py`,
  ASGI app `backend.app.main:app`
- **Tests:** `backend/tests/test_api_flow.py` (TASK-2.5). HTTPX runs the app in process with a
  temporary SQLite database and fake Jev and VLM providers. The flow covers upload through
  confirmation, provider fallback, and recoverable failures.
- **Decision:** [ADR 0031](../adr/0031-implement-meal-scan-api.md),
  [ADR 0044](../adr/0044-implement-meal-review-and-confirmation.md), and
  [ADR 0045](../adr/0045-implement-daily-meal-dashboard.md)

## Conventions

- Base path `/api/v1`. JSON responses validated by Pydantic models
  ([data-contract](data-contract.md)). CORS from `CORS_ORIGINS`.
- Browser clients use relative `/api/v1/` URLs via the [Next.js API proxy](frontend.md#deployment-and-api-proxy).
  Compose forwards these requests to the internal backend service on port 8000.
- Errors: `{"error": {"code": "<snake_case>", "message": "<Vietnamese, user-friendly>"}}`;
  never leak stack traces, provider errors or keys.
- Start one local worker in the foreground with `just backend`. The default address is
  `http://127.0.0.1:8000`. Use `just backend 8001` to choose a different port.
- Press `Ctrl+C` in the server terminal, or run `just backend-stop` from another terminal in this
  repository. Pass the same port when stopping a server started on a different port.
- Scan sessions and confirmed meals are stored in the [database](persistence.md). Open sessions
  expire after `SCAN_SESSION_TTL_MINUTES`. Concurrent updates to the same scan can return 409.
  Confirmation releases the saved JPEG after committing the meal.

Run `just test-coverage` for the offline line and branch report. The 80% gate covers API modules,
services, application startup, and the database and meal-store modules.

## `POST /api/v1/meals/scan`

Request: `multipart/form-data` — `image` (file), optional `use_photo_anyway` (bool).

Flow: [image service](image-service.md) → [scan pipeline](scan-pipeline.md) →
[resolver](nutrition-resolver.md) (if supported dish) → save the JPEG and outcome in a session.
The image limit is 15 MB plus separate multipart framing and form-field limits.
The [FastAPI request-body limit](https://fastapi.tiangolo.com/advanced/request-body-limits/) caps
the full multipart request at the image limit plus 64 KiB, and JSON requests at 64 KiB.

Response 200 — `ScanResponse`:

| Field | When |
| --- | --- |
| `scan_id` | always |
| `status` | `recognized`, `unsupported`, `needs_retake`, or `uncertain` |
| `needs_retake`, `retake_reason` | photo unusable (then no dish fields) |
| `source` (`jev` \| `vlm`), `provider_used` | recognition source and VLM provider, where available |
| `dish_id`, `dish_name`, `nutrition_estimation`, `available_toppings` | supported dish |
| `unsupported_dish_name` | dish not in catalogue (no calories) |
| `alternatives` (≤ 3 `{dish_id, dish_name, score}`) | Jev path |
| `review_options` (up to 4 `DishReviewOption` entries) | Recognized dish and valid catalogue alternatives. Base calories/macros, portion coefficients, tolerance, dish type and toppings for local meal review |
| `vlm_analysis` | VLM path for a supported dish |
| `processing_time_ms` | always |
| `note` | retake, unsupported dish, or uncertain result |

Errors: 400 invalid or unsupported image; 413 too large; 422 validation; 502 recognition failed;
500 unexpected.

## `POST /api/v1/meals/scan/{scan_id}/reject`

Request JSON: `{"rejected_dish_id": "<dish_id>"}`. Re-scans the stored image with the VLM and
the rejection in `context_notes` (see [scan-pipeline](scan-pipeline.md#sai-món-wrong-dish)).
Response: `ScanResponse` (`source = vlm`) under the same scan ID. If the VLM repeats the rejected
dish, `status` is `uncertain` and the response contains a note. A recognized result carries its
catalogue review option using the same contract as a scan. Errors: 404 unknown dish or unknown
or expired `scan_id`; 409 scan already confirmed; 502 VLM failed. A provider failure leaves the
previous session outcome available for a retry.

## `POST /api/v1/meals/confirm`

Request: `ConfirmMealRequest` (`scan_id`, `dish_id`, `dish_name`, `selected_portion`,
`selected_toppings`, `user_note`, `custom_calories`). The server recomputes nutrition with the
resolver (never trusts client numbers, except an explicit `custom_calories` override), stores
the meal and closes the scan session.

Response 201: `ConfirmMealResponse`. A supported dish uses the catalogue name and the selected
portion and toppings. `scan_id` may be omitted for a manual catalogue entry. A name-only dish from
an open scan requires `scan_id`, `dish_id: null`, and `custom_calories`. Its name comes from the
stored outcome and its portion and macros are null. A supported dish's calorie override leaves
the recalculated macros intact. Errors: 404 unknown `dish_id` or unknown or expired `scan_id`;
409 already confirmed; 422 invalid topping or portion, or missing required custom calories.

## Daily journal reads (TASK-3.4)

`GET /api/v1/meals?date=YYYY-MM-DD&timezone=Asia/Ho_Chi_Minh` returns
`DailyMealLogResponse`, containing `meals` (a list of `MealHistoryEntry`, in ascending time order)
and `summary` (`DailySummaryResponse`). Each entry has the saved confirmation values, current
catalogue topping names, calorie override flag, and user note. No scan photo is required.

`GET /api/v1/summary/daily` accepts the same query parameters and returns `DailySummaryResponse`
with `date`, `timezone`, `meal_count`, `calories`, `macronutrients` (total known grams) and
`meals_without_macros` (count of meals lacking at least one main macro).
Both endpoints default to today in `Asia/Ho_Chi_Minh` if the query parameters are omitted.
Validate the date and IANA time zone, returning a friendly 422 on an invalid parameter. The meal
list and its summary are calculated from the same persisted rows, using a half-open UTC interval
for the selected local day. Empty days return an empty list and zero totals. Manually entered
calories count toward the intake even when a meal's macros are absent.

`GET /api/v1/catalogue/dishes` returns a list of `CatalogueDishSummary` with dish IDs, names,
types and topping IDs and names. The data is read from the loaded catalogue. All three endpoints
are read-only and make no recognition calls.
