# Plan 0004: uv + just for tooling, AGENTS.md as the single agent guide

- **ADR:** [docs/adr/0004-uv-just-tooling-and-agents-guide.md](../adr/0004-uv-just-tooling-and-agents-guide.md)
- **Status:** Done (recorded retroactively)
- **Date:** 2026-12-07

## Goal

A reproducible environment (`just setup`), a safe default test command (`just test`), and one
instruction file for AI agents.

## Steps

- [x] `pyproject.toml`: Python 3.12; runtime deps `google-genai`, `openai`, `pillow`,
      `pydantic`, `python-dotenv`; dev group `pytest`, `pytest-asyncio`; pytest settings
      (`testpaths`, `pythonpath`, `live` marker excluded by default).
- [x] `uv lock` + `uv sync` (reused the existing `.venv`).
- [x] Mark the live Gemini test with `@pytest.mark.live`.
- [x] `justfile` with `setup`, `test`, `test-live`, `vlm-config`, `add`, `add-dev`, `upgrade`.
- [x] `AGENTS.md` (project, status, layout, tooling, VLM config, testing, secrets,
      conventions) and `CLAUDE.md` importing it.
- [x] `README.md`: Vietnamese setup section for uv + just.

## Files touched

- New: `pyproject.toml`, `uv.lock`, `justfile`, `AGENTS.md`, `CLAUDE.md`
- Edited: `backend/tests/test_vlm_engine.py`, `README.md`

## Verification

- `just setup` and `just test` (46 passed, 1 live test deselected); `uv run pytest -m live
  --collect-only` selects only the live test.

## Follow-ups

- `.venv` was created under the old folder name; if its scripts misbehave, delete it and run
  `just setup`.
