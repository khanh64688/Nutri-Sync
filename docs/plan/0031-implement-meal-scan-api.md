# Plan 0031: Implement the meal scan API

- **ADR:** [ADR 0031](../adr/0031-implement-meal-scan-api.md)
- **Status:** Done
- **Date:** 2026-12-18

## Goal

Provide the three meal write endpoints with an offline-verified upload, reject, and confirm flow.

## Steps

- [x] Update API and data contracts for the HTTP flow and process-local sessions.
- [x] Add FastAPI, Uvicorn, multipart parsing, and the HTTP test dependency.
- [x] Add an offline HTTP flow test, then implement the app, endpoints, and session lifecycle.
- [x] Verify retakes, validation, provider errors, unsupported dishes, and concurrent confirmation.
- [x] Run `just test` and update task status and indexes.

## Files touched

The FastAPI app and meal endpoints, API models and scan outcome, configuration and environment
template, dependency manifests, API tests, component specs, architecture, `AGENTS.md`, and
local `TODO.md`.

## Verification

`just test` passed 187 offline tests, including nine meal API cases. The generated OpenAPI schema
contains all three operations and the multipart request contract. `uv lock --check --offline`
passed.
