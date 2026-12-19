# ADR 0042: Containerize the frontend and proxy the meal API

- **Status:** Accepted
- **Date:** 2026-12-18
- **Plan:** [Plan 0042](../plan/0042-containerize-frontend-and-proxy-api.md)

## Context

The Next.js app currently runs on the host. The user wants one Compose command to start the
frontend, FastAPI backend, and PostgreSQL together before TASK-3.2 begins uploading images.

## Decision

Build the frontend using its npm lockfile and Next.js standalone production output in a
multi-stage Dockerfile. Add it to `compose.yaml` as `frontend`, published on port 3000 by
default. Run the complete stack with the existing `just docker-up --build` recipe. A backend
health check gates frontend startup.

Use a Next.js external rewrite of `/api/v1/:path*` to the configured backend origin, keeping
browser requests same-origin. The local default is `http://127.0.0.1:8000`; Compose builds
the image with `http://backend:8000` as the target. The rewrite destination and proxy timeout
are resolved during `next build` for production images. Allow a 16 MiB proxy request body and
120-second proxy timeout by default to cover the backend's upload and recognition budgets.

The frontend host port and bind address are configurable in Compose. Loopback is the default;
setting the frontend bind address to `0.0.0.0` allows intentional LAN access for phone testing.
Backend and PostgreSQL continue to use their existing host port bindings and volumes.

## Alternatives considered

- Serve the frontend and backend in one image, which would couple their builds and lifecycles.
- Have the browser call the published backend port directly, which requires configuring CORS
  and a reachable backend URL separately for each client.
- Implement a custom forwarding route, which would duplicate Next.js's existing HTTP proxy.

## Consequences

The full stack runs with one Compose command, and development can also use `just frontend`
with `just backend` or `just docker-up backend`. The frontend sends recognition requests only
when later features explicitly call the API. Rebuild the frontend image after changing its
production rewrite settings.
