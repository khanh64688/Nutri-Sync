# Plan 0045: Implement the daily meal dashboard

- **ADR:** [ADR 0045](../adr/0045-implement-daily-meal-dashboard.md)
- **Status:** Done
- **Date:** 2026-12-19

## Goal

Complete TASK-3.4 so the user can view confirmed meals, daily calorie intake and macro totals
on the existing journal page.

## Steps

- [x] Update the frontend, API, data contract and persistence specs and architecture overview.
- [x] Add timezone-aware read endpoints and coherent meal/summary responses. Regenerate API types.
- [x] Implement the date-based journal, editable calorie goal, macro chart and save receipt link.
- [x] Add backend and browser verification for dates, persisted meals, totals and refresh after save.
- [x] Run offline tests, rebuild and verify Compose, and update the task and document indexes.

## Files touched

`pyproject.toml`, `uv.lock`, `backend/app/api/state.py`, `backend/app/api/endpoints/meals.py`,
`backend/app/api/endpoints/journal.py`, `backend/app/main.py`, `backend/app/data/meal_store.py`,
`backend/app/models/schemas.py`, `backend/tests/`, `frontend/src/types/api.generated.ts`,
`frontend/src/components/DailyLogDashboard.tsx`, `frontend/src/components/MealReviewCard.tsx`,
`frontend/src/app/nhat-ky/page.tsx`, `frontend/src/app/globals.css`, `frontend/tests/`,
`frontend/package.json`, the affected specs, architecture overview, README, agent guide, indexes,
and local `TODO.md`.

## Verification

- `just test` and `just test-coverage` passed (205 offline backend tests, one live test deselected,
  92.01% combined coverage). Tests verify local-day boundaries, both daylight-saving changes,
  browser timezone aliases, empty days, incomplete macros, stored values and invalid inputs.
  The journal module has 100% combined coverage.
- `npm run test:journal` and `npm run test:journal -- --webkit` passed in mobile Chromium/WebKit
  emulation, including goal persistence, date navigation, retry, superseded requests, 320 CSS px
  layout and opening a fresh journal from the saved-meal receipt.
- Existing `npm run test:scan` in both browsers, `npm run test:review`, `npm run test:proxy`,
  `npm run typecheck`, `npm run build`, and `npm run generate:types -- --check` passed.
- `just docker-up --build --wait` rebuilt the frontend and backend with the existing PostgreSQL
  volume. All services are healthy. A production browser read the actual journal and rendered
  the existing saved meals, and the summary matched their persisted calorie total. The catalogue
  endpoint returned all 30 dishes. No test meals were created and no billed recognition calls
  were made during verification.

## Follow-ups

Physical-device interaction checks and live recognition verification remain pending.
