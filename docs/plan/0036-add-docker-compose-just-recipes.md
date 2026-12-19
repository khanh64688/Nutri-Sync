# Plan 0036: Add Docker Compose recipes to just

- **ADR:** [ADR 0036](../adr/0036-add-docker-compose-just-recipes.md)
- **Status:** Done
- **Date:** 2026-12-18

## Steps

- [x] Document the commands in the persistence spec and project guides.
- [x] Add the Docker recipes to `justfile`.
- [x] Verify command expansion, Compose configuration, and the offline test suite.

## Verification

All five recipes and the `docker-up --build` variant expanded to their expected Compose commands.
`docker compose config --quiet` passed, and `just test` passed 197 offline tests.

## Files touched

`justfile`, `docs/specs/persistence.md`, `README.md`, `AGENTS.md`, and the ADR and plan indexes.
