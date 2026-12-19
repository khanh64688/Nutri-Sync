# ADR 0039: Share the PostgreSQL password setting

- **Status:** Accepted
- **Date:** 2026-12-18
- **Plan:** [Plan 0039](../plan/0039-share-postgres-password-setting.md)

## Context

Compose maps `POSTGRES_PASSWORD` to the backend's separate `DATABASE_PASSWORD` setting.
Both services need the same credential.

## Decision

Use `POSTGRES_PASSWORD` in the PostgreSQL container and the backend. Remove
`DATABASE_PASSWORD` from the backend configuration, Compose, and environment template.
The backend continues to accept an explicit password in `DATABASE_URL`, and uses
`POSTGRES_PASSWORD` when a PostgreSQL URL omits its password.

## Alternatives considered

Retaining the separate password setting would require developers to know which password
variable applies to each service.

## Consequences

The existing `POSTGRES_PASSWORD` remains the shared credential. Direct PostgreSQL users
with a password stored only in `DATABASE_PASSWORD` must move it to `POSTGRES_PASSWORD`.
