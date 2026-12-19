# Plan 0040: Bootstrap the mobile web frontend

- **ADR:** [ADR 0040](../adr/0040-bootstrap-mobile-web-frontend.md)
- **Status:** Done
- **Date:** 2026-12-18

## Goal

A developer can install and run the Next.js frontend. The capture and daily log screens share
a touch-friendly Vietnamese layout at phone, tablet and desktop widths.

## Steps

- [x] Update the frontend spec, spec index and architecture component map.
- [x] Add Next.js, React, TypeScript and Tailwind CSS project configuration and npm scripts.
- [x] Implement the shared shell, scan entry screen and log entry screen.
- [x] Generate API types from the local FastAPI OpenAPI schema.
- [x] Document local development and build commands.
- [x] Verify the development script and suppress generated agent guidance in `frontend/`.
- [x] Verify type-check, production build, responsive navigation and offline backend tests.
- [x] Update task and plan status after verification.

## Files touched

`frontend/` (package manifest and lockfile, Next.js, TypeScript and PostCSS configuration, App Router
pages, styles, shared components and generated API types), `README.md`, `.gitignore`,
`docs/specs/frontend.md`, `docs/specs/README.md`, `docs/architecture.md`, `TODO.md` (local), and the
ADR and plan indexes.

## Verification

- `npm ci`, `npm run typecheck`, and `npm run build` passed in `frontend/`.
- `npm run dev` served both routes with HTTP 200 and did not generate a second `AGENTS.md`.
- Playwright with Chrome and WebKit verified both routes, keyboard skip navigation, active route
  state, rendered imagery, 44 px minimum primary controls, and no horizontal overflow. Widths
  covered 320, 390/393, 768, 1024 and 1440 CSS px. The capture controls fit above the fixed
  navigation on the emulated Pixel 5 and iPhone 13. Physical iOS and Android devices were unavailable.
- `npm run generate:types -- --check` passed against the local backend OpenAPI schema.
- `just test` passed all 200 offline backend tests (one live test deselected). No billed calls made.

The Next.js scripts select webpack after the default Turbopack compiler hit a loopback worker
connection error on Windows.

## Follow-ups

TASK-3.2 implements camera capture and compression, TASK-3.3 implements the meal review flow,
and TASK-3.4 implements daily log data and nutrition summaries.
