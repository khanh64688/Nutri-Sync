# Spec: HTTP API (FastAPI)

- **Status:** Planned (TASK-2.3; tests TASK-2.5)
- **Location:** `backend/app/api/endpoints/meals.py` (router), app entry point TBD
- **Tests:** `backend/tests/test_api_flow.py` (`httpx.AsyncClient`, fake Jev/VLM)

## Conventions

- Base path `/api/v1`. JSON responses validated by Pydantic models
  ([data-contract](data-contract.md)). CORS from `CORS_ORIGINS`.
- Errors: `{"error": {"code": "<snake_case>", "message": "<Vietnamese, user-friendly>"}}`;
  never leak stack traces, provider errors or keys.
- FastAPI and an ASGI server are not yet dependencies — add with `just add` under the task's
  ADR/plan.

## `POST /api/v1/meals/scan`

Request: `multipart/form-data` — `image` (file), optional `use_photo_anyway` (bool).

Flow: [image service](image-service.md) → create scan session → [scan pipeline](scan-pipeline.md)
→ [resolver](nutrition-resolver.md) (if supported dish).

Response 200 — `ScanResponse` (planned fields):

| Field | When |
| --- | --- |
| `scan_id` | always |
| `needs_retake`, `retake_reason` | photo unusable (then no dish fields) |
| `source` (`jev` \| `vlm`), `provider_used` | dish recognized |
| `dish_id`, `dish_name`, `nutrition_estimation`, `available_toppings` | supported dish |
| `unsupported_dish_name` | dish not in catalogue (no calories) |
| `alternatives` (≤ 3 `{dish_id, dish_name, score}`) | Jev path |
| `vlm_analysis` | VLM path |
| `processing_time_ms` | always |

Errors: 400 invalid/unsupported image; 413 too large; 422 validation; 502/503 all recognizers
failed (`VLMEngineError`); 500 unexpected.

## `POST /api/v1/meals/scan/{scan_id}/reject`

Request JSON: `{"rejected_dish_id": "<dish_id>"}`. Re-scans the stored image with the VLM and
the rejection in `context_notes` (see [scan-pipeline](scan-pipeline.md#sai-món-wrong-dish)).
Response: `ScanResponse` (`source = vlm`). Errors: 404 unknown or expired `scan_id`; 409 scan
already confirmed; 502/503 VLM failed.

## `POST /api/v1/meals/confirm`

Request: `ConfirmMealRequest` (`scan_id`, `dish_id`, `dish_name`, `selected_portion`,
`selected_toppings`, `user_note`, `custom_calories`). The server recomputes nutrition with the
resolver (never trusts client numbers, except an explicit `custom_calories` override), stores
the meal and closes the scan session.

Response 201: `ConfirmMealResponse`. Errors: 404 unknown `dish_id` / `scan_id`; 422 invalid
topping for the dish or bad portion. Unsupported dishes are confirmed only with
`custom_calories` (otherwise 422 "chưa hỗ trợ tính calo").

## Planned read endpoints (for TASK-3.4)

- `GET /api/v1/meals?date=YYYY-MM-DD` — meals for a day.
- `GET /api/v1/summary/daily?date=YYYY-MM-DD` — calorie/macro totals.
- `GET /api/v1/catalogue/dishes` — dish list for the client (names, toppings; no need to ship
  the whole file).
