# ADR 0036: Add Docker Compose recipes to just

- **Status:** Accepted
- **Date:** 2026-12-18
- **Plan:** [Plan 0036](../plan/0036-add-docker-compose-just-recipes.md)

## Context

The backend and PostgreSQL already run as separate Compose services. Local development uses
several Docker commands to build the backend image and manage the stack.

## Decision

Add separate `just` recipes for a cached backend build, a no-cache backend rebuild, pulling the
PostgreSQL image, starting Compose in detached mode, and stopping Compose with data volumes
preserved. Allow `docker-up` to accept Compose options such as `--build`.

## Alternatives considered

Running raw Docker Compose commands already works. Named recipes make the local workflow easier
to discover from the existing command menu.

## Consequences

Developers can manage the Docker stack through `just` using the existing Compose configuration.
