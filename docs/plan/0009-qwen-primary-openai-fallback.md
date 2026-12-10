# Plan 0009 — Qwen primary VLM with OpenAI fallback

- **ADR:** [ADR 0009](../adr/0009-qwen-primary-openai-fallback.md)
- **Status:** Done
- **Date:** 2026-12-10

## Goal

Use Qwen3.8 Flash by default for VLM image recognition and route primary failures to OpenAI GPT-6 Luna.

## Steps

- [x] Update the VLM, configuration and evaluation specs and the current architecture and product defaults.
- [x] Add the Qwen adapter and its settings, update the environment template and local slot values, and record the evaluation price baseline.
- [x] Add offline tests for the request, validation, token usage and OpenAI fallback.
- [x] Verify the offline suite, resolved slots and evaluation dry run. Update the ADR and plan indexes and the local task notes.

## Files touched

- `docs/specs/{vlm-engine,configuration,evaluation}.md`, `docs/architecture.md`, `docs/PRD_NutriSync_Phase1.md`, `README.md`, `AGENTS.md`, local `TODO.md`
- `backend/app/core/config.py`, `backend/app/services/vlm_engine.py`, `backend/tests/test_vlm_engine.py`
- `.env.example`, local `.env`, `evaluation/model_prices.json`
- ADR and plan indexes and the status line of ADR 0002

## Verification

- `just test` passed all 93 offline tests.
- `just vlm-config` confirmed Qwen3.8 Flash (3.5 s) and OpenAI GPT-6 Luna (4.0 s).
- `just eval-vlm --dry-run` prepared 10 benchmark images, confirmed the slots and reported that `DASHSCOPE_API_KEY` needs to be added locally.

## Follow-ups

TASK-1.4 still needs approval for a live benchmark with configured API keys.
