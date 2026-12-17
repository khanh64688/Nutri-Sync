# Plan 0033: Persist meals and run PostgreSQL in Compose

- **ADR:** [ADR 0033](../adr/0033-persist-meals-and-run-postgres-in-compose.md)
- **Status:** Done
- **Date:** 2026-12-18

## Steps

- [x] Specify persistence, session transitions, and Compose configuration.
- [x] Add async SQLAlchemy models and integrate the database and image storage with the meal API.
- [x] Verify restart, duplicate confirmation, expiry, history, and daily totals offline.
- [x] Build and verify the FastAPI and PostgreSQL Compose services.
- [x] Run `just test` and update task status and indexes.

## Verification

`just test` passed 190 offline tests. `uv lock --check --offline` and `docker compose config --quiet`
passed. In a disposable Compose stack, a seeded scan could be confirmed after restarting FastAPI.
The saved meal and confirmation state survived removing and recreating both service containers.
