# Plan 0038: Centralize Compose database settings

- **ADR:** [ADR 0038](../adr/0038-centralize-compose-database-settings.md)
- **Status:** Done
- **Date:** 2026-12-18

## Goal

Configure Compose PostgreSQL credentials, database name, and host port from `.env`.

## Steps

- [x] Update the configuration and persistence specs and README.
- [x] Update `.env.example` and populate missing settings in the local `.env` without exposing secrets.
- [x] Reference the shared settings in Compose, including the database health check.
- [x] Validate default and overridden Compose configurations, run offline tests, and apply the change to the local stack.

## Files touched

`.env`, `.env.example`, `compose.yaml`, `docs/specs/configuration.md`,
`docs/specs/persistence.md`, `README.md`, and the ADR and plan indexes.

## Verification

Verified resolved Compose wiring with the local settings and overridden user, database, password,
and host port without printing secrets. `just test` passed 197 offline tests.
`docker compose up -d --wait` succeeded. PostgreSQL is healthy, port 5432 is reachable,
and the backend's Swagger UI returns HTTP 200.
