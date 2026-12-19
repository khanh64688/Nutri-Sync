# Plan 0028: Set scan model timeouts to 20 seconds

- **ADR:** [ADR 0028](../adr/0028-set-scan-model-timeouts-to-20-seconds.md)
- **Status:** Done
- **Date:** 2026-12-17

## Goal

Use a 20-second deadline for each Jev and VLM request in the scan pipeline and held-out benchmark.

## Steps

- [x] Update the active specifications and latency budget.
- [x] Update defaults, the environment template, and local timeout overrides.
- [x] Update the existing configuration tests and run `just test` and the balanced dry run.

## Files touched

`backend/app/core/config.py`, the local `.env`, `.env.example`, `AGENTS.md`, the configuration
tests, the active specs and architecture, the ADR and plan indexes, and local `TODO.md`.

## Verification

`just test` passed 150 offline tests. Runtime inspection confirmed all three deadlines at 20 s.
The balanced dry run prepared six photos and displayed both VLM deadlines without API calls.
