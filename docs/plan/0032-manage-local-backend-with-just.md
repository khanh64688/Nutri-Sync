# Plan 0032: Manage the local backend with just

- **ADR:** [ADR 0032](../adr/0032-manage-local-backend-with-just.md)
- **Status:** Done
- **Date:** 2026-12-18

## Steps

- [x] Document the foreground startup and graceful stop commands.
- [x] Add both recipes and the local server launcher.
- [x] Verify startup, the OpenAPI endpoint, and graceful stop on a free port. Run `just test`.

## Files touched

`justfile`, `backend/dev_server.py`, the API spec, `AGENTS.md`, and the ADR and plan indexes.

## Verification

Both recipes expanded correctly. An offline smoke check launched the backend, read OpenAPI, and
confirmed that `backend-stop` completed graceful shutdown. `just test` passed 187 offline tests.
