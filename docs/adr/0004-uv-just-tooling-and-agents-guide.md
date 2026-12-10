# ADR 0004: uv + just for tooling, AGENTS.md as the single agent guide

- **Status:** Accepted
- **Date:** 2026-12-07 (recorded retroactively on 2026-12-08)
- **Plan:** [docs/plan/0004-uv-just-tooling-and-agents-guide.md](../plan/0004-uv-just-tooling-and-agents-guide.md)

## Context

The project had a hand-made `.venv` (created when the folder was still named `Nutri_Sync`) and
no dependency file, so the environment could not be reproduced. Common commands (tests, live
tests, config checks) lived in people's heads. AI agents (Claude Code and others) had no
written project instructions.

## Decision

- **uv** manages Python 3.12, dependencies and `.venv` via `pyproject.toml` + `uv.lock`
  (`package = false`: the project is an app, not a library). Dependencies are added with
  `uv add`, never `pip install`.
- **just** provides the command menu (`justfile`, PowerShell on Windows): `setup`, `test`,
  `test-live`, `vlm-config`, `add`, `add-dev`, `upgrade`.
- pytest config in `pyproject.toml`: `pythonpath = ["."]` (code imports `backend.app...`), and
  tests that call paid APIs are marked `live` and excluded by default.
- **`AGENTS.md`** holds all instructions for AI agents; **`CLAUDE.md`** only imports it
  (`@AGENTS.md`), so there is one copy to maintain.

## Alternatives considered

- **pip + requirements.txt:** no lockfile by default, slower, and Python version not managed.
- **Poetry / PDM:** capable, but uv is faster and covers Python installs too.
- **Makefile instead of just:** `make` is awkward on Windows; just runs natively.
- **Separate CLAUDE.md and AGENTS.md content:** two copies would drift apart.

## Consequences

- `just setup` reproduces the environment; `just test` can never trigger billed API calls.
- Locking moved some packages to newer versions (e.g. openai 3.46 → 3.65); tests pass.
- Contributors need uv and just installed (documented in `README.md`).
