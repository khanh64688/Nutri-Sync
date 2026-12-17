# ADR 0033: Persist meals and run PostgreSQL in Compose

- **Status:** Accepted
- **Date:** 2026-12-18
- **Plan:** [Plan 0033](../plan/0033-persist-meals-and-run-postgres-in-compose.md)

## Context

TASK-2.4 replaces the meal API's process-local sessions and records. A saved photo must remain
available for rejection after restarting the backend. Concurrent requests must preserve a single
confirmation per scan.

## Decision

Use SQLAlchemy async with SQLite as the local default and PostgreSQL in Compose. Store session
outcomes, rejection history, confirmed meals, and unsupported dish observations in the database.
Store JPEGs by relative path on disk. Use a revision check for updates to open sessions, and
commit the state change and meal insertion together under a unique scan ID constraint. Remove
closed or expired photos after the database commit and retry file cleanup on later meal requests.

Create the initial schema at startup. Compute daily summaries from the saved meal rows on demand.
Compose runs FastAPI and PostgreSQL separately with health-gated startup and dedicated volumes for
PostgreSQL data and upload files.

## Alternatives considered

Holding a database transaction throughout a model request would add lock contention. A
precomputed daily summary would require synchronization with the meal log.

## Consequences

Unexpired sessions and meals survive backend restarts. Concurrent changes to the same scan can
return a conflict for the client to retry. Future schema changes require a migration.
