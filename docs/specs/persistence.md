# Spec: Persistence

- **Status:** Implemented (TASK-2.4)
- **Location:** `backend/app/core/database.py`, `backend/app/models/db_models.py`
- **Technology:** SQLAlchemy 2 (async), SQLite for local development and tests, and PostgreSQL
  for Compose. See [ADR 0033](../adr/0033-persist-meals-and-run-postgres-in-compose.md).

## Tables

### `scan_sessions`
Short-lived record of one scan, needed for "Sai món" re-scans without re-upload.

| Column | Type | Notes |
| --- | --- | --- |
| `scan_id` | UUID PK | returned to the client |
| `image_path` | text, nullable | generated filename relative to `UPLOAD_DIR` |
| `created_at`, `expires_at` | timestamp | TTL `SCAN_SESSION_TTL_MINUTES` |
| `status` | `open` \| `confirmed` \| `expired` | |
| `source` | `jev` \| `vlm` \| null | last recognizer used |
| `outcome_json` | JSON | last `ScanOutcome` incl. recognition, retake state, and alternatives |
| `rejected_dish_ids` | JSON list | dishes the user rejected |
| `revision` | integer | protects updates against concurrent requests |

### `meal_logs`

| Column | Type | Notes |
| --- | --- | --- |
| `meal_id` | UUID PK | |
| `scan_id` | UUID FK, unique and nullable | one confirmed meal per scan |
| `logged_at` | timestamp (UTC) | |
| `dish_id`, `dish_name` | text | `dish_id` null for unsupported dishes |
| `portion` | text | |
| `topping_ids` | JSON list | |
| `calories`, `protein_g`, `carbs_g`, `fat_g`, `fiber_g` | numbers | as confirmed |
| `calories_overridden` | bool | `custom_calories` used |
| `source` | `jev` \| `vlm` | for statistics |
| `user_note` | text | ≤ 500 chars |

### Daily summaries
Compute per-day calories, macros, and meal count on read. The repository takes a half-open UTC
time interval, so callers can supply the UTC boundaries of a local date. Missing macro values
from manually entered meals contribute no known grams to the totals.

### `unsupported_dish_log`
`id`, `dish_name` (from the VLM), `vlm_dish_id`, `scan_id`, `created_at` — used to choose dishes
to add to the [catalogue](catalogue.md).

## Rules

- Operations: save a meal, list a day's meals, daily totals, create/read/expire scan sessions.
- Expired open sessions are marked `expired` on startup or on later meal writes. Confirmation
  closes the session and inserts the meal in the same transaction. Cleanup deletes closed or
  expired JPEGs after the transaction and retries pending deletions on later writes.
- Reject reads the image and outcome before calling the model. It writes a new outcome only if
  the session remains open, unexpired, and on the same revision.
- No user accounts in Phase 1 (single user); add `user_id` columns if accounts are introduced.
- Images are never stored in the database, only paths; `UPLOAD_DIR` is git-ignored.
- Startup creates the initial schema. Future schema changes go through migrations.

## Run with Docker Compose

Run `docker compose up --build` from the repository root. The backend publishes port 8000 on
loopback. Set `BACKEND_PORT` for a different host port. PostgreSQL uses the internal service name
`db` and has no host port mapping. The backend reads provider settings from `.env` at runtime.
`POSTGRES_PASSWORD` is shared by the two services. Its built-in value is for local development.

The `postgres_data` volume holds database rows, and `uploads` holds active scan photos. A normal
`docker compose down` preserves both volumes. [Compose networking](https://docs.docker.com/compose/how-tos/networking/)
and [PostgreSQL image storage](https://hub.docker.com/_/postgres) describe the container settings.
