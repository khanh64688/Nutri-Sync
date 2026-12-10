# Plan 0003: Configure the primary and fallback VLM slots independently

- **ADR:** [docs/adr/0003-per-slot-vlm-configuration.md](../adr/0003-per-slot-vlm-configuration.md)
- **Status:** Done (recorded retroactively)
- **Date:** 2026-12-07

## Goal

Provider, model and timeout for each slot are set only by `VLM_PRIMARY_*` / `VLM_FALLBACK_*`.

## Steps

- [x] `config.py`: add `VLM_PRIMARY_MODEL`, `VLM_PRIMARY_TIMEOUT_SECONDS`,
      `VLM_FALLBACK_PROVIDER`, `VLM_FALLBACK_MODEL`; remove `OPENAI_MODEL`, `GEMINI_MODEL`,
      `VLM_TIMEOUT_SECONDS`.
- [x] `vlm_engine.py`: providers take a required `model_name`; add `build_provider()` and
      `build_default_providers()` with validation; rename `timeout_seconds` →
      `primary_timeout_seconds`.
- [x] Rewrite the VLM section of `.env.example` and the local `.env` (keys preserved).
- [x] Update PRD (FR-03, risk table) and the TASK-1.3 description to the new setting names
      (task list now in `TODO.md`, see ADR 0006).
- [x] Tests: Luna→Gemini, swapped order, same provider with different models, identical
      fallback rejected (allowed when disabled), unknown provider, empty model.

## Files touched

- Edited: `backend/app/core/config.py`, `backend/app/services/vlm_engine.py`, `.env.example`,
  `.env` (local, not committed), `docs/PRD_NutriSync_Phase1.md`, the task list (now `TODO.md`),
  `backend/tests/test_vlm_engine.py`

## Verification

- `just test`: 46 passed (offline). `just vlm-config` shows
  `openai:gpt-6-luna 3.5s → gemini:gemini-3.8-flash 4.0s`.
