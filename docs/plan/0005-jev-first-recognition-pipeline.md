# Plan 0005: Adopt the Jev-first recognition pipeline

- **ADR:** [docs/adr/0005-jev-first-recognition-pipeline.md](../adr/0005-jev-first-recognition-pipeline.md)
- **Status:** In progress
- **Date:** 2026-12-08

## Goal

Scans go Jev-first (photo check + dish → portion + toppings) with the existing VLM engine as
fallback; dishes outside the catalogue show their name only. Done when the pipeline runs end to
end through the API and the benchmark compares Jev-first with VLM-only.

## Part A — Update the docs (this change)

- [x] ADR 0005 → Accepted; record "show name only" for dishes not in the catalogue and the
      changed role of the evaluation.
- [x] Task list (now `TODO.md`, ADR 0006): add TASK-1.5 (Jev validation), TASK-1.6 (Jev
      service), TASK-1.7 (scan pipeline); edit TASK-2.2, 2.3, 2.4, 3.3, 4.1, 4.2; update counters.
- [x] PRD: scope, user journey, FR-03/FR-04/FR-05, NFRs, risks, acceptance criteria.
- [x] AGENTS.md: project summary, status, layout.

## Part B — Validate Jev (TASK-1.5)

- [ ] Get a TypeSafe API key; add `TYPESAFE_API_KEY` to `config.py` and `.env.example`.
- [ ] `just add typesafe-sdk==<exact version>` (pinned: SDK has had breaking minor releases).
- [ ] Write `evaluation/scripts/compare_jev_vs_vlm.py`: Jev calls built from
      `nutrition_ref.json`; Luna via `VLMEngine`; compare with `ground_truth.json` on the
      **`tune` set only** (30 images, ADR 0007) (dish, portion, toppings, calorie MAE/MAPE,
      confident-wrong rate, hand-off rate, P50/P95 latency, cost).
- [ ] Add a few non-food / blurry images to test the photo check.
- [ ] **Ask the user before running** (billed calls to Jev and Luna).
- [ ] Set thresholds (`JEV_DISH_MIN_SCORE`, `JEV_IMAGE_MIN_SCORE`) from the results; record the
      numbers in ADR 0005.

## Part C — Build (TASK-1.6, TASK-1.7, then adjusted Phase 2–4 tasks)

- [x] `backend/app/services/jev_service.py` + tests with a fake Jev client (ADR 0018).
- [x] Shared recognition result in `schemas.py` (dish_id or unsupported name, portion, toppings,
      source, alternatives); `ScanResponse` fields `source`, `alternatives`, `needs_retake`,
      `unsupported_dish_name`.
- [x] `config.py` / `.env.example`: `JEV_ENABLED`, `JEV_MODEL` (provider alias),
      `JEV_TIMEOUT_SECONDS`, thresholds. The service logs the reported version (ADR 0018).
- [x] `backend/app/services/scan_pipeline.py` (routing: retake / Jev / VLM / Jev error) + tests (ADR 0021).
- [ ] Phase 2–4 tasks as rewritten in `TODO.md` (2.2, 2.3, 2.4, 3.3, 4.1, 4.2); designs in
      `docs/specs/`.

## Files touched

- Part A: `docs/adr/0005-…`, `docs/plan/0005-…`, the task list (now `TODO.md`),
  `docs/PRD_NutriSync_Phase1.md`, `AGENTS.md`, ADR/plan indexes.
- Parts B–C: listed above.

## Verification

- Part A: documentation only; `just test` unaffected.
- Part B: the live comparison (needs the user's OK).
- Part C: `just test` with fake Jev/VLM clients; benchmark run in TASK-4.1.
