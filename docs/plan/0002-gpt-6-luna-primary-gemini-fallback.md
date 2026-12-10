# Plan 0002: GPT-6 Luna as primary VLM, Gemini 3.8 Flash as fallback

- **ADR:** [docs/adr/0002-gpt-6-luna-primary-gemini-fallback.md](../adr/0002-gpt-6-luna-primary-gemini-fallback.md)
- **Status:** Done (recorded retroactively)
- **Date:** 2026-12-07

## Goal

Every scan calls GPT-6 Luna first and falls back to Gemini 3.8 Flash, with both calls
time-limited and the OpenAI request working with reasoning models.

## Steps

- [x] Make the engine choose primary/fallback from configuration instead of hard-coding Gemini
      first (`backend/app/services/vlm_engine.py`).
- [x] OpenAI provider: drop `temperature`, use `chat.completions.parse`, send
      `reasoning_effort` only when `OPENAI_REASONING_EFFORT` is set.
- [x] Add a fallback timeout (`VLM_FALLBACK_TIMEOUT_SECONDS`, default 4.0s) with a clear
      "fallback timed out" error.
- [x] Default models: `gpt-6-luna` primary, `gemini-3.8-flash` fallback
      (`backend/app/core/config.py`, `.env.example`, local `.env`).
- [x] Update PRD (FR-03, scope, risk table) and the TASK-1.3 description (task list now in
      `TODO.md`, see ADR 0006).
- [x] Tests: fallback timeout, OpenAI request shape (no temperature, optional effort).

## Files touched

- Edited: `backend/app/services/vlm_engine.py`, `backend/app/core/config.py`, `.env.example`,
  `docs/PRD_NutriSync_Phase1.md`, the task list (now `TODO.md`), `backend/tests/test_vlm_engine.py`

## Verification

- Offline tests pass (mock providers). **No real request has been sent to Luna or Gemini yet.**
- Pending: TASK-1.4 live run on 10 images (billed — needs the user's OK) to confirm the model
  ID, schema parsing and latency.
