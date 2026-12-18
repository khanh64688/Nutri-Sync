# Plan 0039: Share the PostgreSQL password setting

- **ADR:** [ADR 0039](../adr/0039-share-postgres-password-setting.md)
- **Status:** Done
- **Date:** 2026-12-18

## Goal

Both the PostgreSQL service and backend authenticate using one environment variable,
`POSTGRES_PASSWORD`.

## Steps

- [x] Update the configuration and persistence specs.
- [x] Replace `DATABASE_PASSWORD` in the backend, Compose, and environment template, and remove it from the local `.env`.
- [x] Test the shared configuration setting and run the offline suite.
- [x] Rebuild and start the backend container, and verify both services.

## Files touched

`backend/app/core/config.py`, `backend/app/main.py`, `backend/tests/test_config.py`,
`compose.yaml`, `.env.example`, local `.env`, the affected specs, and the ADR and plan indexes.

## Verification

Verified the resolved Compose configuration uses the same password setting in both services
without displaying secrets. `just test` passed 200 offline tests. `docker compose up -d --build
--wait` succeeded, PostgreSQL remained healthy, and the rebuilt backend returned HTTP 200.
