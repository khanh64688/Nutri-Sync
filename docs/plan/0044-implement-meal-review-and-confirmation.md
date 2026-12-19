# Plan 0044: Implement meal review and confirmation

- **ADR:** [ADR 0044](../adr/0044-implement-meal-review-and-confirmation.md)
- **Status:** Done
- **Date:** 2026-12-19

## Goal

Complete TASK-3.3 so a scan result can be corrected, adjusted and saved from the mobile web app.

## Steps

- [x] Update the API, frontend, scan pipeline, nutrition resolver and data contract specs, and the architecture overview.
- [x] Add typed catalogue review options to scan and reject responses and regenerate API types.
- [x] Implement deterministic client nutrition calculations and the meal review card.
- [x] Connect alternative selection, explicit reject, retake override, confirmation and saved states.
- [x] Extend offline API and mobile-browser tests for the complete review flow and calculation parity.
- [x] Verify the frontend and backend, rebuild Compose, and update the docs, indexes and task status.

## Files touched

`backend/app/models/schemas.py`, `backend/app/api/endpoints/meals.py`, `backend/tests/test_api_flow.py`,
`frontend/src/types/api.generated.ts`, `frontend/src/components/CameraCapture.tsx`,
`frontend/src/components/MealReviewCard.tsx`, `frontend/src/services/mealReview.ts`,
`frontend/src/app/globals.css`, `frontend/tests/`, `frontend/package.json`, the affected specs,
architecture overview, `README.md`, `AGENTS.md`, ADR and plan indexes, and local `TODO.md`.

## Verification

- `just test` passed (201 offline tests, one live test deselected). The new API test confirms a
  Jev alternative with its own catalogue portion/toppings without calling recognition again.
- `npm run test:review` matched the Python resolver for all 1,056 portion and topping selections
  across all 30 catalogue dishes, including rounding, tolerance and unscaled toppings.
- `npm run test:scan` and `npm run test:scan -- --webkit` passed with Chromium/Pixel 7 and
  WebKit/iPhone 13 emulation, including review at 320 CSS px. Cases cover local edits and
  alternative selection, reject retry and VLM review, retake override, unsupported manual calories,
  confirmation retry, duplicate-submit prevention, expired and already-confirmed scans.
- `npm run test:proxy`, `npm run typecheck`, `npm run build` and
  `npm run generate:types -- --check` passed.
- `just docker-up --build --wait` rebuilt the backend and frontend and reported all three services
  healthy. Verified HTTP 200 for the frontend, the deployed `review_options` OpenAPI field, and
  HTTP 404 `scan_not_found` for a nonexistent scan confirmation through the frontend proxy.
  No test meals were inserted into the Compose database and no billed recognition calls were made.

## Follow-ups

TASK-3.4 exposes the daily meal log and nutrition summary. Physical-device interaction checks and
automated live recognition runs remain pending.
