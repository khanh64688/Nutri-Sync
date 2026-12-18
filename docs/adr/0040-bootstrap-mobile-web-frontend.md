# ADR 0040: Bootstrap the mobile web frontend

- **Status:** Proposed
- **Date:** 2026-12-18
- **Plan:** [Plan 0040](../plan/0040-bootstrap-mobile-web-frontend.md)

## Context

TASK-3.1 needs a runnable mobile-first frontend before camera capture, meal review and the
daily log can be implemented. The frontend spec defines Next.js, React, TypeScript and Tailwind CSS.

## Decision

Create a Next.js App Router project under `frontend/`, managed by npm with a lockfile. Establish
a responsive Vietnamese app shell with two routes for scanning and the daily log, shared
navigation, accessible touch targets and safe-area spacing. Each route exposes the upcoming
feature's entry point and its current availability.

Generate TypeScript API contracts from FastAPI's OpenAPI schema so later tasks can use the
backend's actual request and response types. Provide development, build and type-check commands.
Use Next.js's webpack compiler because the Turbopack PostCSS worker cannot connect over loopback
in the current Windows environment.
Disable Next.js's generated agent rules and agent upgrade workflow to keep the repository's root
`AGENTS.md` as the single shared guide.

## Alternatives considered

- A single-page React SPA would also support the workflows, but the frontend spec calls for Next.js.
- Building the capture and log workflows now would increase the scope beyond TASK-3.1.

## Consequences

The project has a consistent layout and typed API boundary for the remaining frontend tasks.
Running it requires Node.js and npm. Camera access, scan requests, meal confirmation and
the daily log's data integration are scheduled for TASK-3.2–3.4.
