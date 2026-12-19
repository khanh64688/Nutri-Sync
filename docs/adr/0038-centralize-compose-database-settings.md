# ADR 0038: Centralize Compose database settings

- **Status:** Accepted
- **Date:** 2026-12-18
- **Plan:** [Plan 0038](../plan/0038-centralize-compose-database-settings.md)

## Context

The PostgreSQL username, database name, and host port are fixed in Compose. The password is
already configurable. Local developers need to manage these settings in one place.

## Decision

Define `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB`, and `POSTGRES_PORT` in `.env` and
`.env.example`. Compose derives the backend connection URL, database container environment,
health check, and host port from these values. Keep the current development defaults for
existing `.env` files and runs without `.env`. The backend continues to connect to `db:5432`
and receives the password separately.

## Alternatives considered

Keeping a second full PostgreSQL connection URL in `.env` would require synchronizing the
same credentials and database name across multiple settings.

## Consequences

The host port can be changed without changing the backend's connection address. Changing
initialization credentials on an existing PostgreSQL volume requires updating the roles or
databases inside PostgreSQL. Direct backend runs continue to use the independent `DATABASE_URL`.
