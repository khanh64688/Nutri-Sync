# Plan 0024: Materialize a balanced portion subset

- **ADR:** [ADR 0024](../adr/0024-materialize-balanced-portion-subset.md)
- **Status:** Done
- **Date:** 2026-12-17

## Goal

Deliver a standalone ground-truth JSON with one existing held-out photo in each of the six camera angle and portion cells.

## Steps

- [x] Record the selection and use in the evaluation spec.
- [x] Materialize the six original records in a separate dataset file.
- [x] Verify exact record equality, balance, and split membership offline.
- [x] Update both indexes and record completion.

## Files touched

Evaluation spec, derived dataset JSON, ground-truth tests, ADR and plan indexes.

## Verification

Run `just test` and verify that creating the derivative preserves the source dataset and split file.

All 144 offline tests passed. The subset matches the six source records, and the benchmark dry
run still prepares all 30 held-out images.
