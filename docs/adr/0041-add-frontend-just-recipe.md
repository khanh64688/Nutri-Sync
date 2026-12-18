# ADR 0041: Add the frontend development command to just

- **Status:** Accepted
- **Date:** 2026-12-18
- **Plan:** [Plan 0041](../plan/0041-add-frontend-just-recipe.md)

## Context

Starting the Next.js development server currently requires changing into `frontend/`
and running npm. The user wants a root-level `just frontend` command.

## Decision

Add a foreground `just frontend` recipe that invokes the existing npm development script,
with an optional port argument defaulting to 3000.

## Alternatives considered

Running npm manually requires more steps for daily development.

## Consequences

The frontend can be started from the repository root and stopped with Ctrl+C. Its dependencies
must be installed first using `npm ci` in `frontend/`.
