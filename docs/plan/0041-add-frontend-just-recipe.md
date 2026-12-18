# Plan 0041: Add the frontend development command to just

- **ADR:** [ADR 0041](../adr/0041-add-frontend-just-recipe.md)
- **Status:** Done
- **Date:** 2026-12-18

## Goal

Run the existing Next.js development server from the repository root with `just frontend`.

## Steps

- [x] Update the frontend spec.
- [x] Add the recipe and document it in the README and agent command table.
- [x] Verify the recipe and run the offline backend tests.

## Files touched

`justfile`, `README.md`, `AGENTS.md`, `docs/specs/frontend.md`, and ADR and plan indexes.

## Verification

Verified the default and custom port commands with `just --dry-run`. `just frontend 3100`
served HTTP 200 and `just test` passed all 200 offline tests. No billed calls were made.
