# Plan 0042: Containerize the frontend and proxy the meal API

- **ADR:** [ADR 0042](../adr/0042-containerize-frontend-and-proxy-api.md)
- **Status:** Done
- **Date:** 2026-12-18

## Goal

The existing Compose command starts the Next.js frontend together with FastAPI and PostgreSQL.
Browser requests to `/api/v1` are forwarded to FastAPI in both Compose and local development.

## Steps

- [x] Update the frontend, API, persistence and configuration specs and architecture overview.
- [x] Configure the Next.js rewrite, standalone output and proxy limits.
- [x] Add the frontend Dockerfile, build context exclusions and Compose service with health checks.
- [x] Document Compose and local development workflows and configuration.
- [x] Verify local proxy forwarding, type checking, production build and offline backend tests.
- [x] Build and start the Compose stack and verify the frontend and proxy with offline requests.
- [x] Record the verification results and update the indexes.

## Files touched

`frontend/next.config.ts`, `frontend/package.json`, `frontend/tests/`, `frontend/Dockerfile`,
`frontend/.dockerignore`, `frontend/.env.example`, `compose.yaml`, `.env.example`, `README.md`,
`AGENTS.md`, affected specs and spec index, architecture overview, and ADR and plan indexes.

## Verification

- `npm run test:proxy` passed against a fake upstream, verifying GET query parameters, JSON,
  15 MB multipart upload integrity, and response status, headers and body.
- `npm run typecheck`, `npm run build`, and `just test` passed (200 offline backend tests).
- `just docker-up --build --wait` successfully built both application images and started all
  three healthy services. The frontend pages and optimized image returned HTTP 200.
- Direct and proxied API responses matched for a disallowed method (405), invalid confirmation
  (422) and corrupt 15 MB image (400). The local `just frontend 3100` workflow also returned
  the matching 422 response from the Compose backend. No billed calls were made.
