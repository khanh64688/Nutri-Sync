# Spec: Configuration

- **Status:** Partially implemented. Server, Luna-first VLM settings ([ADR 0012](../adr/0012-luna-primary-qwen-fallback.md)),
  paths, Jev credentials, model, and score thresholds ([ADR 0014](../adr/0014-save-jev-threshold-defaults.md)) are available.
  Jev enablement, timeouts, and database settings are planned.
- **Location:** `backend/app/core/config.py` (single `settings` object), values from `.env`
  (template `.env.example`)

## Rules

- `config.py` is the only place that reads environment variables.
- Every new setting is added to both `config.py` and `.env.example` (with a placeholder for
  secrets). `.env` is git-ignored and never printed, logged or committed.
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
| `DASHSCOPE_API_KEY` | — | ✅ | Secret for Alibaba Cloud Model Studio, shared by any slot using Qwen |
| `DASHSCOPE_BASE_URL` | `https://dashscope-intl.aliyuncs.com/compatible-mode/v1` | ✅ | OpenAI-compatible Model Studio base URL. Set it to match the region or workspace of the key. |
| `OPENAI_API_KEY` | — | ✅ | Secret, shared by any slot using OpenAI |
| `OPENAI_REASONING_EFFORT` | empty | ✅ | Optional (`minimal`, `low`, …); sent only if set |
| `GEMINI_API_KEY` | — | ✅ | Secret, shared by any slot using Gemini |
| `VLM_PRIMARY_PROVIDER` | `openai` | ✅ | `qwen` \| `openai` \| `gemini` |
| `VLM_PRIMARY_MODEL` | `gpt-6-luna` | ✅ | Model for the primary slot |
| `VLM_PRIMARY_TIMEOUT_SECONDS` | `10` | ✅ | Limit for the primary call only |
| `VLM_FALLBACK_ENABLED` | `true` | ✅ | Use the fallback slot on primary failure |
| `VLM_FALLBACK_PROVIDER` | `qwen` | ✅ | `qwen` \| `openai` \| `gemini` |
| `VLM_FALLBACK_MODEL` | `qwen3.8-flash` | ✅ | Model for the fallback slot |
| `VLM_FALLBACK_TIMEOUT_SECONDS` | `12` | ✅ | Timer starts when the fallback call starts |
| `NUTRITION_REF_PATH` | `backend/app/data/nutrition_ref.json` | ✅ | Catalogue location |
| `UPLOAD_DIR` | `backend/app/uploads` | ✅ | Stored images (git-ignored) |
| `DATABASE_URL` | `sqlite:///./backend/app/data/nutrisync.db` | ⬜ in `.env.example` only | Read by the persistence layer (TASK-2.4) |
| `TYPESAFE_API_KEY` | — | ✅ | Secret for Jev (TASK-1.5/1.6) |
| `JEV_ENABLED` | `true` | ⬜ | `false` = VLM-only pipeline (also used by the benchmark) |
| `JEV_MODEL` | `jev-latest` | ✅ | Jev model alias: `jev-latest` (stable) or `jev-preview`. TypeSafe offers no pinned version, so the version that answered is recorded from each response (ADR 0008). The TASK-1.5 script checks the name against the account's model list before any paid call |
| `JEV_TIMEOUT_SECONDS` | TBD (TASK-1.5) | ⬜ | Limit per Jev call |
| `JEV_DISH_MIN_SCORE` | `0.70` | ✅ | Planned scan pipeline hands off to the VLM below this score |
| `JEV_IMAGE_MIN_SCORE` | `0.05` | ✅ | Planned scan pipeline requests a retake below this usability score |
| `SCAN_SESSION_TTL_MINUTES` | TBD | ⬜ | How long a scan's image is kept for "wrong dish" re-scans |

## Validation

- Unknown provider → `ValueError` naming `VLM_PRIMARY_PROVIDER` / `VLM_FALLBACK_PROVIDER`.
- Empty model → `ValueError` naming `VLM_*_MODEL`.
- Fallback identical to primary (same provider and model) while `VLM_FALLBACK_ENABLED=true`
  → `ValueError`.
- Jev score thresholds outside the inclusive range 0.0–1.0 or with invalid numeric syntax raise
  `ValueError` naming the setting.
- Planned: require `JEV_MODEL` when `JEV_ENABLED=true`.
