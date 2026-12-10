# Spec: Persistence

- **Status:** Planned (TASK-2.4)
- **Location:** `backend/app/core/database.py`, `backend/app/models/db_models.py`
- **Technology:** SQLAlchemy 2 (async), SQLite for dev/test (`DATABASE_URL`), PostgreSQL for
  production. SQLAlchemy is not yet a dependency — add under the task's ADR/plan.

## Tables

### `scan_sessions`
Short-lived record of one scan, needed for "Sai món" re-scans without re-upload.

| Column | Type | Notes |
| --- | --- | --- |
| `scan_id` | UUID PK | returned to the client |
| `image_path` | text | normalised WebP under `UPLOAD_DIR` |
| `created_at`, `expires_at` | timestamp | TTL `SCAN_SESSION_TTL_MINUTES` |
| `status` | `open` \| `confirmed` \| `expired` | |
| `source` | `jev` \| `vlm` \| null | last recognizer used |
| `recognition_json` | JSON | last `RecognitionResult` incl. scores and alternatives |
| `rejected_dish_ids` | JSON list | dishes the user rejected |

### `meal_logs`

| Column | Type | Notes |
| --- | --- | --- |
| `meal_id` | UUID PK | |
| `scan_id` | UUID FK, nullable | |
| `logged_at` | timestamp (UTC) | |
| `dish_id`, `dish_name` | text | `dish_id` null for unsupported dishes |
| `portion` | text | |
| `topping_ids` | JSON list | |
| `calories`, `protein_g`, `carbs_g`, `fat_g`, `fiber_g` | numbers | as confirmed |
| `calories_overridden` | bool | `custom_calories` used |
| `source` | `jev` \| `vlm` | for statistics |
| `user_note` | text | ≤ 500 chars |

### `daily_summaries`
Per-day totals (date, calories, protein, carbs, fat, meal count), updated on confirm — or
computed on read if simpler (decide in the task's ADR).

### `unsupported_dish_log`
`id`, `dish_name` (from the VLM), `vlm_dish_id`, `scan_id`, `created_at` — used to choose dishes
to add to the [catalogue](catalogue.md).

## Rules

- Operations: save a meal, list a day's meals, daily totals, create/read/expire scan sessions.
- Expired sessions: delete the stored image and mark `expired` (background task or on access).
- No user accounts in Phase 1 (single user); add `user_id` columns if accounts are introduced.
- Images are never stored in the database, only paths; `UPLOAD_DIR` is git-ignored.
- Schema changes after the first release go through migrations (tool to be chosen by ADR).
