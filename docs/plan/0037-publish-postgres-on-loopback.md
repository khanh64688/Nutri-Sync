# Plan 0037: Publish PostgreSQL on loopback

- **ADR:** [ADR 0037](../adr/0037-publish-postgres-on-loopback.md)
- **Status:** Done
- **Date:** 2026-12-18

## Goal

Local database clients can reach the Compose PostgreSQL service at `127.0.0.1:5432`.

## Steps

- [x] Update the persistence spec and README.
- [x] Add the loopback port mapping to `compose.yaml`.
- [x] Validate the Compose configuration and run offline tests.
- [x] Apply the Compose change and verify the published port.

## Files touched

`compose.yaml`, `docs/specs/persistence.md`, `README.md`, and the ADR and plan indexes.

## Verification

`docker compose config --quiet` passed. `just test` passed 197 offline tests.
After `docker compose up -d`, PostgreSQL was healthy and `docker compose port db 5432` returned
`127.0.0.1:5432`.
