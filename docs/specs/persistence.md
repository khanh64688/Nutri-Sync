# Spec: Persistence

- **Status:** Implemented (TASK-2.4, PostgreSQL configuration per ADRs 0038 and 0039, daily
  journal totals per ADR 0045)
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
time interval, so callers can supply the UTC boundaries of a local date. The journal computes
totals from the same retrieved rows that it displays, preventing a concurrent save from making
the meal list and its summary inconsistent. Missing macro values from manually entered meals
contribute no known grams to the totals and are counted as incomplete meals.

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

The following recipes manage the stack from the repository root.

| Command | Action |
| --- | --- |
| `just docker-build` | Build the backend image using the build cache |
| `just docker-rebuild` | Build the backend image from scratch, bypassing the build cache |
| `just docker-pull-db` | Pull the configured official PostgreSQL image |
| `just docker-up` | Start frontend, backend and PostgreSQL in detached mode |
| `just docker-up --build` | Build the frontend and backend images and start all three services |
| `just docker-up backend` | Start the backend and PostgreSQL for local frontend development |
| `just docker-down` | Stop and remove the service containers while preserving data volumes |

The backend publishes port 8000 on loopback. Set `BACKEND_PORT` for a different host port.
Configure PostgreSQL in `.env` using `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, and
`POSTGRES_PORT`. Their development defaults are provided in `.env.example`. Compose derives
the backend connection URL and database health check from the configured user and database.
The backend connects to the internal service `db:5432`, and local database clients connect to
`127.0.0.1` on `POSTGRES_PORT` (default 5432). The backend and database use `POSTGRES_PASSWORD`.
The frontend proxies HTTP API requests to the backend's internal port 8000.
Running the backend directly uses its own `DATABASE_URL` (SQLite by default). For a PostgreSQL
connection URL without a password, the backend uses `POSTGRES_PASSWORD` as well.

The PostgreSQL image uses the user, password, and database settings to initialize a new data
volume. For an existing volume, update roles or databases in PostgreSQL when changing credentials
or the database name in `.env`.

The `postgres_data` volume holds database rows, and `uploads` holds active scan photos.
`just docker-down` preserves both volumes. [Compose networking](https://docs.docker.com/compose/how-tos/networking/)
and [PostgreSQL image storage](https://hub.docker.com/_/postgres) describe the container settings.
