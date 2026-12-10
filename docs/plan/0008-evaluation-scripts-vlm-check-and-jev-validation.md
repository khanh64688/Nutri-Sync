# Plan 0008: Evaluation scripts for the VLM check (TASK-1.4) and Jev validation (TASK-1.5)

- **ADR:** [docs/adr/0008-evaluation-scripts-vlm-check-and-jev-validation.md](../adr/0008-evaluation-scripts-vlm-check-and-jev-validation.md)
- **Status:** In progress
- **Date:** 2026-12-08

## Goal

`just eval-vlm` (TASK-1.4) and `just eval-jev` (TASK-1.5) exist, are covered by offline tests,
show a cost estimate and ask before any billed call. Running them (billed) is a separate step
that needs the user's OK.

## Steps

- [x] Specs: evaluation (scripts, outputs, simulation, how to run), vlm-engine (`usage`),
      configuration (`TYPESAFE_API_KEY`, `JEV_MODEL`), jev-service (question design tested in
      1.5), image-service (known gap: WebP vs Jev).
- [x] `vlm_engine.py`: `TokenUsage`, `analyze_image_with_usage()`, `VLMInferenceResult.usage`;
      OpenAI and Gemini read token counts from their responses.
- [x] `config.py` + `.env.example`: `TYPESAFE_API_KEY`, `JEV_MODEL`.
- [x] `just add typesafe-sdk==0.7.6`.
- [x] `evaluation/model_prices.json`.
- [x] `evaluation/scripts/common.py`, `jev_questions.py`, `test_vlm_standalone.py`,
      `compare_jev_vs_vlm.py` (+ package `__init__.py` files).
- [x] `justfile`: `eval-vlm`, `eval-jev`.
- [x] Tests: `backend/tests/test_evaluation.py` (image preparation, calorie formula vs ground
      truth, question building, answer parsing, Jev-first simulation and threshold choice, cost,
      dry runs with no network); `test_vlm_engine.py` (usage on result).
- [x] `just test` passes; dry runs of both scripts work without keys.
- [x] Update `AGENTS.md` layout/status, `TODO.md`, ADR/plan indexes.
- [x] Deviation (2026-12-08): TypeSafe offers only `jev-latest` / `jev-preview`, no pinned
      version. Default `JEV_MODEL=jev-latest`; the script prints and saves the account's model
      list and the `model` each response reports (ADR 0008 point 7, specs updated).
- [ ] **Not in this plan's automatic steps:** the billed runs (`just eval-vlm`, `just eval-jev`)
      — only with the user's OK. After the 1.5 run, record the chosen thresholds in ADR 0005 and
      mark TASK-1.4 / 1.5 done.

## Files touched

- New: `evaluation/__init__.py`, `evaluation/scripts/__init__.py`, `evaluation/scripts/common.py`,
  `evaluation/scripts/jev_questions.py`, `evaluation/scripts/test_vlm_standalone.py`,
  `evaluation/scripts/compare_jev_vs_vlm.py`, `evaluation/model_prices.json`,
  `backend/tests/test_evaluation.py`, ADR/plan 0008.
- Edited: `backend/app/services/vlm_engine.py`, `backend/app/core/config.py`, `.env.example`,
  `pyproject.toml`, `uv.lock`, `justfile`, `backend/tests/test_vlm_engine.py`, specs
  (evaluation, vlm-engine, configuration, jev-service, image-service), `AGENTS.md`, indexes,
  `TODO.md` (local).

## Verification

- `just test` (offline; no network).
- `just eval-vlm --dry-run` and `just eval-jev --dry-run` run without API keys and make no calls.
- Billed runs: only after the user's OK.

## Follow-ups

- TASK-1.6 moves the question builders from `evaluation/scripts/jev_questions.py` into
  `backend/app/services/jev_service.py`; the 1.5 script then imports them from there.
- TASK-2.1 needs an ADR: output JPEG/PNG within Jev's size limits instead of WebP.
- Add real non-food photos to `evaluation/dataset/extras/` if the synthetic extras are not
  enough to set `JEV_IMAGE_MIN_SCORE`.
