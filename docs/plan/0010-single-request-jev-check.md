# Plan 0010 — Single-request Jev check

- **ADR:** [ADR 0010](../adr/0010-single-request-jev-check.md)
- **Status:** Done
- **Date:** 2026-12-10

## Goal

Give developers one `just` command that verifies a live Jev inference with a single photo.

## Steps

- [x] Specify the command in the evaluation spec.
- [x] Add the recipe, command and offline test.
- [x] Verify `just test` and the command's dry run, and update the ADR and plan indexes.

## Files touched

`docs/specs/evaluation.md`, `justfile`, `evaluation/scripts/check_jev.py`, `backend/tests/test_evaluation.py`, and the ADR and plan indexes.

## Verification

`just test` passed all 95 offline tests. `just check-jev --dry-run` selected `SMP-001` and resolved the model to `jev-latest`. Live inference remains pending.
