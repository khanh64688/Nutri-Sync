# Plan 0029: Implement the deterministic nutrition resolver

- **ADR:** [ADR 0029](../adr/0029-implement-deterministic-nutrition-resolver.md)
- **Status:** Done
- **Date:** 2026-12-17

## Goal

Recalculate calories and macros locally when a user changes a recognized portion from standard
to small.

## Steps

- [x] Update the resolver and data contract specs.
- [x] Test the public scan and resolver flow with one fake provider response.
- [x] Implement catalogue calculations, topping selection, and unsupported dish handling.
- [x] Use the resolver in evaluation and verify all 60 benchmark references.
- [x] Run `just test` and update the task status and indexes.

## Files touched

`backend/app/models/schemas.py`, `backend/app/services/nutrition_service.py`,
`backend/tests/test_nutrition_service.py`, `backend/tests/test_vlm_engine.py`,
`evaluation/scripts/common.py`, the resolver and evaluation specs, the architecture and index
tables, `AGENTS.md`, and local `TODO.md`.

## Verification

`just test` passed 156 offline tests. The standard-to-small correction used a single fake model
response. The resolver reproduced all 60 stored nutrition references. Replaying the full and
balanced results yielded the same calorie metrics in both modes.
