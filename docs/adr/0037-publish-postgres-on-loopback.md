# ADR 0037: Publish PostgreSQL on loopback

- **Status:** Accepted
- **Date:** 2026-12-18
- **Plan:** [Plan 0037](../plan/0037-publish-postgres-on-loopback.md)

## Context

Local database clients need to connect to the PostgreSQL container from the host PC.

## Decision

Publish container port 5432 on host address `127.0.0.1:5432`. The backend continues to connect
through the Compose service name `db`.

## Alternatives considered

Publishing on all host interfaces would also allow other machines to reach the database,
which is unnecessary for local development.

## Consequences

Host database clients can connect using the existing database credentials. Port 5432 must be
available on the host.
