# Spec: Configuration

- **Status:** Implemented. Server, VLM, paths, Jev, database, and scan session settings are available.
  Jev and both VLM slots default to 20 seconds per request.
  Compose PostgreSQL settings are centralized in `.env` (ADR 0038), with one shared password
  setting for the backend and database (ADR 0039). Compose frontend and proxy settings are
  available (ADR 0042).
- **Location:** `backend/app/core/config.py` (single `settings` object), values from `.env`
  (template `.env.example`)

## Rules

- `config.py` is the only place in the backend that reads environment variables.
- Every new backend setting is added to both `config.py` and `.env.example`. Compose-only
  settings are consumed by `compose.yaml` and documented in `.env.example` (with a placeholder
  for secrets). `.env` is git-ignored and never printed, logged or committed.
- Frontend build settings are read in `frontend/next.config.ts`. Local overrides use
  `frontend/.env.local` (template `frontend/.env.example`); Compose supplies its internal
  backend origin and proxy timeout at build time.
- Model names, providers, timeouts and thresholds are configuration, never hard-coded.
- Invalid VLM configuration raises at import time (backend refuses to start) with a message
  naming the bad setting.
- `just vlm-config` prints the resolved VLM slots without secrets.

## Settings

| Setting | Default | Status | Meaning |
| --- | --- | --- | --- |
| `ENVIRONMENT` | `development` | ✅ | Environment name |
| `HOST` / `PORT` | `0.0.0.0` / `8000` | ✅ | API bind address |
| `DEBUG` | `true` | ✅ | Debug mode |
| `CORS_ORIGINS` | localhost:3000/5173 | ✅ | Comma-separated frontend origins |
| `FRONTEND_PORT` | `3000` | ✅ | Compose frontend host port |
| `FRONTEND_BIND_HOST` | `127.0.0.1` | ✅ | Compose frontend host bind address |
| `BACKEND_ORIGIN` | `http://127.0.0.1:8000` (local), `http://backend:8000` (Compose) | ✅ | Frontend proxy upstream origin (build setting) |
| `BACKEND_PROXY_TIMEOUT_MS` | `120000` | ✅ | Frontend proxy upstream timeout in milliseconds (build setting) |
| `DASHSCOPE_API_KEY` | — | ✅ | Secret for Alibaba Cloud Model Studio, shared by any slot using Qwen |
| `DASHSCOPE_BASE_URL` | `https://dashscope-intl.aliyuncs.com/compatible-mode/v1` | ✅ | OpenAI-compatible Model Studio base URL. Set it to match the region or workspace of the key. |
| `OPENAI_API_KEY` | — | ✅ | Secret, shared by any slot using OpenAI |
| `OPENAI_REASONING_EFFORT` | empty | ✅ | Optional (`minimal`, `low`, …); sent only if set |
| `GEMINI_API_KEY` | — | ✅ | Secret, shared by any slot using Gemini |
| `VLM_PRIMARY_PROVIDER` | `openai` | ✅ | `qwen` \| `openai` \| `gemini` |
| `VLM_PRIMARY_MODEL` | `gpt-6-luna` | ✅ | Model for the primary slot |
| `VLM_PRIMARY_TIMEOUT_SECONDS` | `20` | ✅ | Limit for the primary call only |
| `VLM_FALLBACK_ENABLED` | `true` | ✅ | Use the fallback slot on primary failure |
| `VLM_FALLBACK_PROVIDER` | `qwen` | ✅ | `qwen` \| `openai` \| `gemini` |
| `VLM_FALLBACK_MODEL` | `qwen3.8-flash` | ✅ | Model for the fallback slot |
| `VLM_FALLBACK_TIMEOUT_SECONDS` | `20` | ✅ | Timer starts when the fallback call starts |
| `NUTRITION_REF_PATH` | `backend/app/data/nutrition_ref.json` | ✅ | Catalogue location |
| `UPLOAD_DIR` | `backend/app/uploads` | ✅ | Stored images (git-ignored) |
| `DATABASE_URL` | `sqlite:///./backend/app/data/nutrisync.db` | ✅ | SQLite or PostgreSQL URL used by the async persistence layer |
| `POSTGRES_USER` | `nutrisync` | ✅ | Compose PostgreSQL role |
| `POSTGRES_PASSWORD` | empty (backend), `nutrisync-dev` (Compose) | ✅ | Shared PostgreSQL password. The backend uses it when `DATABASE_URL` omits its password. |
| `POSTGRES_DB` | `nutrisync` | ✅ | Compose PostgreSQL database name |
| `POSTGRES_PORT` | `5432` | ✅ | PostgreSQL host port published on loopback |
| `TYPESAFE_API_KEY` | — | ✅ | Secret for Jev (TASK-1.5/1.6) |
| `JEV_ENABLED` | `true` | ✅ setting | TASK-1.7 uses `false` for VLM-only routing |
| `JEV_MODEL` | `jev-latest` | ✅ | Jev model alias: `jev-latest` (stable) or `jev-preview`. TypeSafe offers no pinned version, so the version that answered is recorded from each response (ADR 0008). The TASK-1.5 script checks the name against the account's model list before any paid call |
| `JEV_TIMEOUT_SECONDS` | `20` | ✅ | Deadline per Jev service call, in seconds |
| `JEV_DISH_MIN_SCORE` | `0.70` | ✅ | Minimum confidence for a Jev catalogue dish decision |
| `JEV_IMAGE_MIN_SCORE` | `0.05` | ✅ | Minimum Jev usability probability for a food photo |
| `SCAN_SESSION_TTL_MINUTES` | `15` | ✅ | Positive whole minutes a scan session is available for re-scan or confirm |

## Validation

- Unknown provider → `ValueError` naming `VLM_PRIMARY_PROVIDER` / `VLM_FALLBACK_PROVIDER`.
- Empty model → `ValueError` naming `VLM_*_MODEL`.
- Fallback identical to primary (same provider and model) while `VLM_FALLBACK_ENABLED=true`
  → `ValueError`.
- Jev score thresholds outside the inclusive range 0.0–1.0 or with invalid numeric syntax raise
  `ValueError` naming the setting.
- `JEV_TIMEOUT_SECONDS` must be a finite number greater than zero. `JEV_MODEL` is required
  when `JEV_ENABLED=true`.
