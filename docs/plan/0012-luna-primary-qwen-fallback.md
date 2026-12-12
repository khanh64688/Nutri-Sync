# Plan 0012: Use GPT-6 Luna as primary VLM with Qwen fallback

- **ADR:** [ADR 0012](../adr/0012-luna-primary-qwen-fallback.md)
- **Status:** Done
- **Date:** 2026-12-13

## Goal

Select GPT-6 Luna first and Qwen3.8 Flash on failure in the environment template, local
environment, and runtime defaults. Give the slots 10 s and 12 s respectively.

## Steps

- [x] Align the configuration, VLM, scan, and evaluation specs with the new default settings.
- [x] Update the runtime defaults and environment values. Cover template and runtime parity with
  an offline test.
- [x] Update the architecture, PRD, README, agent guide, and local task progress. Register both records.
- [x] Run `just test`, confirm the resolved slots, and dry-run the evaluator.

## Files touched

- `.env.example`, local `.env`, `backend/app/core/config.py`, `backend/app/services/vlm_engine.py`,
  and `backend/tests/test_vlm_engine.py`
- `AGENTS.md`, `README.md`, `docs/architecture.md`, `docs/PRD_NutriSync_Phase1.md`, and the affected specs
- ADR 0009 status, ADR 0012, this plan, both indexes, and local `TODO.md` if present

## Verification

`just test` passed 97 offline tests, including the runtime and template checks. `just vlm-config`
and `just eval-vlm --slot engine --dry-run` confirmed Luna at 10 s and Qwen at 12 s.
The billed engine check is tracked in TASK-1.4.
