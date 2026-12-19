# AGENTS.md

Guidance for AI coding agents (Claude Code, Codex, Cursor, ...) working in this repository.
`CLAUDE.md` only points here — keep all shared instructions in this file.

## Agent skills

### Issue tracker

For GitHub Issues in `khanh64688/Nutri-Sync`, read [the tracker guide](docs/agents/issue-tracker.md).

### Triage labels

Before triaging an issue, read [the label mapping](docs/agents/triage-labels.md).

### Domain docs

Before exploring the domain, read [the single-context rules](docs/agents/domain.md).

## Project

**NutriSync (Phase 1) — Food Vision Nutrition Parser.** A research pipeline that estimates
nutrition for **Vietnamese dishes** from a phone photo:

1. **Jev-first recognition** ([ADR 0005](docs/adr/0005-jev-first-recognition-pipeline.md)):
   TypeSafe's Jev (typed decision model) checks the photo, then picks the dish, portion and
   toppings from the catalogue in `backend/app/data/nutrition_ref.json` (30 dishes). Questions
   are generated from the catalogue, so adding a dish needs no code.
2. **VLM fallback:** the VLM engine (GPT-6 Luna → Qwen3.8 Flash) runs only when Jev says
   "other dish", scores below threshold, errors/times out, or the user taps "sai món" after
   Jev's 2–3 alternatives. An unusable photo asks the user to retake — no VLM call.
3. Calories/macros are **never** produced by any model. A deterministic resolver computes a
   min–nominal–max range from the catalogue. **Dishes not in the catalogue show their name
   only** ("chưa hỗ trợ tính calo") and are logged for catalogue growth.
4. The user confirms portion (small/standard/large) and toppings (human-in-the-loop).

Docs:
- `docs/PRD_NutriSync_Phase1.md` — product requirements and NFRs (**Vietnamese**).
- `docs/architecture.md` — how the system fits together; `docs/specs/` — one spec per
  component (behaviour, inputs/outputs, status). Specs are the source of truth for behaviour.
- `docs/adr/` + `docs/plan/` — decisions and the plan for each change.
- `TODO.md` (repo root) — task list with stable IDs `TASK-0.1` … `TASK-4.3`. It is
  **git-ignored** (the user's local working file): it may be missing in a fresh clone, and
  committed docs must not depend on its contents.

## Status

- Phase 0 (reference data + 60-image benchmark in `evaluation/dataset/`): done.
- Phase 1 (AI core, 7/7): TASK-1.1–1.7 are implemented. The tuning runs are recorded in
  [ADR 0015](docs/adr/0015-record-phase-one-evaluation-results.md).
- Phase 2 is complete. TASK-2.1–2.5 cover image preparation, the nutrition resolver, FastAPI
  meal endpoints, SQLAlchemy persistence, Docker Compose with PostgreSQL, and offline backend tests.
- Phase 3 is complete. TASK-3.1 implements the frontend shell and API proxy. Compose runs all three services.
  TASK-3.2 implements native camera/photo selection, client-side compression and scan results.
  TASK-3.3 implements dish alternatives, local portion/topping adjustments and saving a confirmed meal.
  TASK-3.4 implements the date-based daily meal log, editable calorie goal and macro summary.
- Phase 4 is complete. TASK-4.1 has saved full and balanced held-out benchmark runs. TASK-4.2
  generates offline metrics and charts (`just report-charts`); TASK-4.3 publishes
  [experimental results](docs/EXPERIMENTAL_RESULTS.md), the course report, and the user guide.
  Physical-device and independent nutrition validation remain follow-up research. Ask before
  billed calls, including `just eval-benchmark`.

When you finish a task, tick it in `TODO.md` and update its progress table (if the file
exists locally), and update the status line of the affected spec.

## Change workflow: ADR → plan → implement (mandatory)

**Every change** — code, config, dependencies, tooling, data, or docs — follows this order
([ADR 0001](docs/adr/0001-record-changes-with-adr-and-plan.md)):

1. **Write the ADR first:** `docs/adr/NNNN-<slug>.md` (next free number; template in
   `docs/adr/README.md`) — context, decision, alternatives, consequences. Status `Proposed`.
2. **Then write the plan:** `docs/plan/NNNN-<slug>.md` with the **same number and slug**
   (template in `docs/plan/README.md`) — steps, files touched, verification.
3. **Update the affected spec(s)** in `docs/specs/` (and `docs/architecture.md` if components or
   flows change) so they describe the new behaviour.
4. **Only then implement.** Tick plan steps as you finish them; if the work deviates, update the
   plan and spec. Set the ADR to `Accepted` once the user agrees with the decision, and the plan
   to `Done` when finished.
5. Add both to the index tables in `docs/adr/README.md` and `docs/plan/README.md`.

Don't start editing code before the ADR and plan exist. Small changes get short records, not
none. Never rewrite an old ADR — supersede it with a new one and update the old status line.

## Layout

```text
backend/app/core/config.py      Settings loaded from .env (single source of config)
backend/app/core/prompts.py     System / few-shot / user prompts (Vietnamese)
backend/app/models/schemas.py   Pydantic v2 data contract (VLM output, API request/response)
backend/app/services/vlm_engine.py  Providers (Qwen, OpenAI, Gemini) + VLMEngine primary/fallback
backend/app/services/jev_service.py    Jev typed decisions from catalogue
backend/app/services/scan_pipeline.py  routing: retake / Jev / VLM
backend/app/data/nutrition_ref.json Nutrition reference DB
backend/app/data/catalogue.py   Shared catalogue loader
backend/tests/                  pytest suite
evaluation/dataset/             ground_truth.json + benchmark images + splits.json (tune/test)
evaluation/scripts/             TASK-1.4 / 1.5 scripts (billed; `--dry-run` is free) + helpers
evaluation/model_prices.json    USD per 1M tokens per provider:model (cost per scan)
evaluation/results/             Saved per-image results of billed runs
docs/architecture.md            System overview (components, flows, data, config)
docs/specs/                     One spec per component — source of truth for behaviour
docs/adr/                       Architecture Decision Records (one per change, numbered)
docs/plan/                      Implementation plans, same number/slug as their ADR
TODO.md                         Task list (git-ignored, local only)
```

## Tooling: uv + just

Python 3.12, dependencies and `.venv` are managed by **uv** (`pyproject.toml`, `uv.lock`).
Common commands are **just** recipes (`justfile`); run `just` to list them.

| Task | Command |
| --- | --- |
| Install / refresh env | `just setup` (= `uv sync`) |
| Start / stop local backend | `just backend` / `just backend-stop` (optional port argument, default 8000) |
| Start local frontend | `just frontend` (optional port argument, default 3000; stop with Ctrl+C) |
| Build / rebuild backend Docker image | `just docker-build` / `just docker-rebuild` |
| Pull PostgreSQL image | `just docker-pull-db` |
| Start / stop full Docker Compose stack | `just docker-up [--build]` / `just docker-down` |
| Start only the Compose backend and PostgreSQL | `just docker-up backend` |
| Offline frontend proxy test | `npm --prefix frontend run test:proxy` |
| Offline frontend scan test | `npm --prefix frontend run test:scan` (Playwright browsers required) |
| Offline frontend nutrition parity test | `npm --prefix frontend run test:review` (uses Python resolver) |
| Offline frontend journal test | `npm --prefix frontend run test:journal` (Playwright browsers required) |
| Offline tests | `just test` (extra args go to pytest: `just test -k fallback`) |
| Offline backend coverage | `just test-coverage` (80% combined line and branch minimum) |
| Live (billed) API tests | `just test-live` |
| Show resolved primary/fallback models | `just vlm-config` |
| TASK-1.4 VLM check (billed; `--dry-run` free) | `just eval-vlm` |
| TASK-1.5 Jev vs VLM (billed; `--dry-run` free) | `just eval-jev` |
| TASK-4.1 held-out benchmark (billed; `--dry-run` free) | `just eval-benchmark` |
| TASK-4.2 reproducible metrics and report charts (offline) | `just report-charts` |
| Add a dependency | `just add <pkg>` / `just add-dev <pkg>` |
| Upgrade deps | `just upgrade` |

Rules:
- Use `uv add` / `uv remove` (or the just recipes) — never `pip install`, and never hand-edit
  `uv.lock`. Commit `pyproject.toml` and `uv.lock` together.
- Run Python through `uv run ...` so the project env is used.
- Imports are absolute from the repo root (`from backend.app...`); pytest is configured with
  `pythonpath = ["."]`.

## VLM configuration

Configure the independent slots in `.env` using `.env.example` as the template. The defaults are
GPT-6 Luna and Qwen3.8 Flash fallback, with 20 seconds per slot. See the
[configuration spec](docs/specs/configuration.md) for settings read by `backend/app/core/config.py`.

- Providers: `qwen` | `openai` | `gemini`. Both slots may use the same provider with different models.
- Each timeout covers only its own call; worst case total = primary + fallback timeout.
- API keys are per provider (`DASHSCOPE_API_KEY`, `OPENAI_API_KEY`, `GEMINI_API_KEY`).
  Set `DASHSCOPE_BASE_URL` to the OpenAI-compatible endpoint for the key's Model Studio region
  or workspace when it differs from the Singapore default. `OPENAI_REASONING_EFFORT` is optional.
- Invalid config (unknown provider, empty model, fallback identical to primary while enabled)
  raises at import time on purpose.
- Do not hard-code model names in code; add new providers by subclassing `BaseVLMProvider`
  and registering them in `_PROVIDER_FACTORIES` in `vlm_engine.py`.
- Don't send `temperature` to OpenAI reasoning models (GPT-5+/GPT-6 reject it).

## Testing

- `just test` must pass before you report work as done. Unit tests use mock providers — they
  never hit the network.
- Tests marked `@pytest.mark.live` call real, **paid** APIs and are excluded by default.
  **Ask the user before running `just test-live`** or any script that calls a VLM API
  (including TASK-1.4/1.5/4.1 batch runs over the benchmark images).
- Add tests alongside behaviour changes (`backend/tests/test_<module>.py`).

## Secrets & safety

- Never print, log, commit or paste the contents of `.env` or API keys. `.env` is git-ignored;
  only `.env.example` (placeholders) is committed. When you add a setting, add it to both
  `config.py` and `.env.example`.
- Don't commit or push unless the user asks.

## Conventions

- Code, identifiers, docstrings and comments: English. Product docs and user-facing UI text:
  Vietnamese (keep diacritics; files are UTF-8).
- Pydantic v2 models for every data boundary; validate VLM output against the schema.
- `dish_id` values are snake_case and must match keys in `nutrition_ref.json`.
- Keep the VLM to recognition; any calorie arithmetic belongs in the deterministic resolver.
- PRD targets to keep in mind: P50 ≤ 2.5s / P95 ≤ 4.5s end-to-end, JSON parse failure < 1%,
  AI cost ≤ $0.0008 per scan.
