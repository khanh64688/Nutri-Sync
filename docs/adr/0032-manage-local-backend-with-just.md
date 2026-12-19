# ADR 0032: Manage the local backend with just

- **Status:** Accepted
- **Date:** 2026-12-18
- **Plan:** [Plan 0032](../plan/0032-manage-local-backend-with-just.md)

## Context

Local users need short commands to start and stop the backend from the repository root.

## Decision

Add `just backend` and `just backend-stop` with a default port of 8000. Run Uvicorn in the
foreground on `127.0.0.1`. The launcher watches a marker in its project environment so a command
in another terminal can request graceful shutdown. The operating system manages the port binding.

## Alternatives considered

Stopping the process bound to a port could stop a different application. The marker gives the
local startup command its own stop mechanism.

## Consequences

The commands work without a background service or an HTTP shutdown endpoint.
