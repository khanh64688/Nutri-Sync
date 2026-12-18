# NutriSync Architecture (Phase 1)

How the system fits together. For *why*, see the [ADRs](adr/); for component detail, the
[specs](specs/); for product requirements, the [PRD](PRD_NutriSync_Phase1.md) (Vietnamese);
for remaining work, [TODO.md](../TODO.md).

> Status legend: ✅ implemented · 🟡 partially implemented · ⬜ planned. See the component map
> for the current status of each part of the system.

## 1. Purpose

Estimate calories and macros for **Vietnamese dishes** from a phone photo, quickly and cheaply,
with the user confirming the result. Targets (PRD): end-to-end P50 ≤ 2.5s / P95 ≤ 4.5s, AI
cost ≤ $0.0008 per scan, JSON parse failures < 1%.

## 2. Core principles

1. **Models recognize; the table calculates.** No model ever produces a calorie number.
   Calories and macros come only from the catalogue (`nutrition_ref.json`) via a deterministic
   formula. Dishes outside the catalogue show their **name only** ([ADR 0005](adr/0005-jev-first-recognition-pipeline.md)).
2. **Jev first, VLM when needed.** A cheap typed decision model (TypeSafe Jev) answers
   closed-set questions generated from the catalogue; the VLM handles hard cases.
3. **Typed boundaries.** Every model output and API payload is a Pydantic v2 model.
4. **Human in the loop.** The user confirms dish, portion and toppings; recalculation is local.
5. **Configuration, not code.** Models, providers, timeouts and thresholds live in `.env`.

## 3. Component map

| Component | Location | Status | Spec |
| --- | --- | :---: | --- |
| Catalogue (30 dishes, FCT-based) | `backend/app/data/nutrition_ref.json` | ✅ | [catalogue](specs/catalogue.md) |
| Data contract | `backend/app/models/schemas.py` | 🟡 | [data-contract](specs/data-contract.md) |
| Configuration | `backend/app/core/config.py`, `.env` | 🟡 | [configuration](specs/configuration.md) |
| VLM engine + prompts | `backend/app/services/vlm_engine.py`, `backend/app/core/prompts.py` | ✅ | [vlm-engine](specs/vlm-engine.md) |
| Jev service | `backend/app/services/jev_service.py` | ✅ | [jev-service](specs/jev-service.md) |
| Scan pipeline (orchestrator) | `backend/app/services/scan_pipeline.py` | ✅ | [scan-pipeline](specs/scan-pipeline.md) |
| Nutrition resolver | `backend/app/services/nutrition_service.py` | ✅ | [nutrition-resolver](specs/nutrition-resolver.md) |
| Image service | `backend/app/services/image_service.py` | ✅ | [image-service](specs/image-service.md) |
| HTTP API (FastAPI) | `backend/app/main.py`, `backend/app/api/endpoints/meals.py` | ✅ | [api](specs/api.md) |
| Persistence (SQLAlchemy 2) | `backend/app/core/database.py`, `backend/app/models/db_models.py` | ✅ | [persistence](specs/persistence.md) |
| Mobile web frontend | `frontend/` | 🟡 | [frontend](specs/frontend.md) |
| Benchmark & evaluation | `evaluation/` | 🟡 | [evaluation](specs/evaluation.md) |

```text
┌──────────── Mobile web (frontend) ────────────┐
│ Camera + client compression → Confirmation UI │
└───────────────────────┬───────────────────────┘
                        │ Same-origin /api/v1 (multipart image / JSON)
                 Next.js API proxy
                        │ HTTP to backend:8000 (Compose)
┌───────────────────────▼───────────────────────────────────────────────┐
│ FastAPI  /api/v1/meals/scan · /scan/{id}/reject · /confirm            │
│   │                                                                   │
│   ├─► Image service (JPEG 280–1024 px, ≤300 KB)                        │
│   ├─► Scan pipeline ──► Jev service ──► TypeSafe Jev API              │
│   │         │                                                         │
│   │         └─(hand-off)─► VLM engine ─► GPT-6 Luna ─► Qwen3.8 Flash  │
│   ├─► Nutrition resolver ◄── catalogue (nutrition_ref.json)           │
│   └─► Persistence (meal_logs, daily_summaries, scan_sessions)         │
└───────────────────────────────────────────────────────────────────────┘
```

## 4. Scan flow

```mermaid
flowchart TD
    A[Photo uploaded] --> B[Image service: JPEG]
    B --> C{Jev call 1:<br/>food? usable? which dish?}
    C -- unusable photo --> R[needs_retake<br/>user retakes or 'Dùng ảnh này']
    C -- 'other' or dish score < threshold --> V[VLM engine]
    C -- Jev error / timeout --> V
    C -- confident dish --> D[Jev call 2:<br/>portion + this dish's toppings]
    D --> N[Nutrition resolver]
    V -- dish in catalogue --> N
    V -- dish not in catalogue --> U[Name only:<br/>'Chưa hỗ trợ tính calo'<br/>logged]
    N --> S[Confirmation screen]
    S -- 'Sai món' --> L[Jev's next 2–3 dishes]
    L -- still wrong --> V2[VLM re-scan with<br/>rejected dish in context_notes]
    V2 --> N
    S -- confirm --> P[(meal_logs)]
```

Routing rules in full: [scan-pipeline spec](specs/scan-pipeline.md).

### Jev service internals (✅)

The backend service loads catalogue options, sends typed TypeSafe questions, and returns
validated photo, dish, portion, and topping decisions. The comparison script uses the same
question builders, client, and parsers. The scan pipeline uses the service's typed
results to decide whether to ask for a retake, continue with Jev, or hand off to the VLM.

The held-out runner calls the scan pipeline directly twice per test image, once in each mode.
It records the effective cutoffs and per-stage telemetry for the paired comparison.

The meal API stores scan outcomes in the database and uploaded JPEGs under `UPLOAD_DIR` so reject
can reuse them. Confirm saves the recalculated meal and closes its session in one transaction.
Docker Compose runs Next.js, FastAPI and PostgreSQL as separate services. Next.js forwards
same-origin `/api/v1/` requests to the internal FastAPI service on port 8000. FastAPI and
PostgreSQL use dedicated data and upload volumes. See [ADR 0033](adr/0033-persist-meals-and-run-postgres-in-compose.md)
and [ADR 0042](adr/0042-containerize-frontend-and-proxy-api.md).

### VLM engine internals (✅)

Primary slot (default `openai:gpt-6-luna`, 20 s) → on error or timeout → fallback slot
(default `qwen:qwen3.8-flash`, its own 20 s timer) → both fail → `VLMEngineError`.
The two VLM slots have a 40 s combined timeout budget. See
[ADR 0012](adr/0012-luna-primary-qwen-fallback.md),
[ADR 0028](adr/0028-set-scan-model-timeouts-to-20-seconds.md), and
[ADR 0003](adr/0003-per-slot-vlm-configuration.md).

## 5. Data

| Data | Location | Used by |
| --- | --- | --- |
| Catalogue: dishes, base portion, portion coefficients, toppings, standard components | `backend/app/data/nutrition_ref.json` | Jev questions, VLM prompt, resolver, UI topping list |
| Benchmark: 60 labelled images, split 30 `tune` / 30 `test` (`splits.json`, ADR 0007) | `evaluation/dataset/` | TASK-1.4, 1.5 (`tune`), 4.1 (`test`) |
| Meal log, daily summaries, scan sessions | SQLite / PostgreSQL | API, frontend |

Calorie formula (verified against all 60 ground-truth samples):
`nominal = base_calories × portion_coefficient + Σ topping_calories`; macros likewise;
`min/max = nominal × (1 ∓ tolerance%)` with tolerance 12% (dry, snack) or 20% (soup).

## 6. Configuration

Backend configuration: `backend/app/core/config.py`, values from `.env` (template `.env.example`).
The frontend proxy uses build-time settings in `frontend/next.config.ts`, supplied by Compose
or local frontend environment overrides.
VLM slots: `VLM_{PRIMARY,FALLBACK}_{PROVIDER,MODEL,TIMEOUT_SECONDS}`, `VLM_FALLBACK_ENABLED`;
Jev settings: `TYPESAFE_API_KEY`, `JEV_ENABLED`, `JEV_MODEL`, `JEV_TIMEOUT_SECONDS`,
`JEV_DISH_MIN_SCORE`, `JEV_IMAGE_MIN_SCORE`. Full list: [configuration spec](specs/configuration.md).

## 7. Failure handling

| Failure | Behaviour |
| --- | --- |
| Unusable photo | Ask to retake; no model call beyond Jev call 1 |
| Jev error / timeout | Hand off to the VLM engine |
| VLM primary error / timeout | VLM fallback slot |
| Both VLM slots fail | `VLMEngineError` → friendly API error (HTTP 5xx) |
| Dish not in catalogue | Name only, no calories, logged for catalogue growth |
| Invalid configuration | Backend refuses to start with a message naming the setting |

## 8. Cost and latency budget (estimates, to be measured in TASK-1.5 / 4.2)

| Path | Calls | Expected cost | Expected latency |
| --- | --- | --- | --- |
| Jev-only (ordinary photo) | 2 Jev | ≈ $0 (Jev input ~$0.042/1M tokens, output free) | 2 round trips; image latency unpublished |
| Jev → VLM hand-off | 1–2 Jev + GPT-6 Luna | Depends on token usage | Up to 20 s per Jev call plus up to 20 s for Luna |
| VLM fallback slot | + Qwen3.8 Flash | Depends on token usage and deployment | Up to another 20 s |

## 9. Tooling

uv (Python 3.12, `pyproject.toml`, `uv.lock`) and just (`justfile`): `just setup`,
`just test` (offline, never billed), `just test-live` (billed), `just vlm-config`.
See [ADR 0004](adr/0004-uv-just-tooling-and-agents-guide.md).

## 10. Decisions

| ADR | Decision |
| --- | --- |
| [0001](adr/0001-record-changes-with-adr-and-plan.md) | ADR → plan → implement for every change |
| [0002](adr/0002-gpt-6-luna-primary-gemini-fallback.md) | Original GPT-6 Luna / Gemini ordering (superseded by ADR 0009) |
| [0003](adr/0003-per-slot-vlm-configuration.md) | Independent primary/fallback slot settings |
| [0004](adr/0004-uv-just-tooling-and-agents-guide.md) | uv + just, AGENTS.md |
| [0005](adr/0005-jev-first-recognition-pipeline.md) | Jev-first recognition, VLM fallback, name-only for unknown dishes |
| [0006](adr/0006-architecture-specs-and-todo.md) | Architecture doc, specs, TODO.md |
| [0009](adr/0009-qwen-primary-openai-fallback.md) | Qwen adapter and initial Qwen-first order (slot defaults superseded by ADR 0012) |
| [0012](adr/0012-luna-primary-qwen-fallback.md) | GPT-6 Luna primary with Qwen3.8 Flash fallback |
