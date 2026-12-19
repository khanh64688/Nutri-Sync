# Plan 0018: Implement the Jev recognition service

- **ADR:** [ADR 0018](../adr/0018-implement-jev-service.md)
- **Status:** Done
- **Date:** 2026-12-14

## Goal

Complete TASK-1.6 with a reusable TypeSafe Jev adapter and typed recognition results.

## Steps

- [x] Update the Jev, data contract, configuration, evaluation, and pipeline specs and the architecture overview.
- [x] Move the existing Jev adapter and share the catalogue loader. Update the benchmark and smoke check imports.
- [x] Implement both typed operations, configured cutoffs, request deadline, failure handling, and telemetry.
- [x] Verify the public service operations with a fake TypeSafe SDK. Run `just test` and the Jev dry runs.
- [x] Update task progress and the ADR and plan indexes.

## Files touched

- Backend service, catalogue loader, Pydantic schemas, central settings, and `.env.example`.
- Jev evaluation scripts, offline service and settings tests, component specs, and architecture.
- Project status in `AGENTS.md`, local `TODO.md`, and the ADR and plan indexes.

## Verification

Use fake SDK responses to verify the request envelope, catalogue options, typed outputs,
cutoffs, ranked alternatives, unknown and malformed answers, SDK errors, and timeout.
`just test` passed 129 offline tests. `just check-jev --dry-run` and `just eval-jev --dry-run`
both completed without API calls.

## Follow-ups

TASK-1.7 implements routing and the shared `RecognitionResult`. TASK-2.1 handles image
normalisation for uploads.
