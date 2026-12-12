# Plan 0014: Save the benchmark-tuned Jev thresholds

- **ADR:** [ADR 0014](../adr/0014-save-jev-threshold-defaults.md)
- **Status:** Done
- **Date:** 2026-12-13

## Goal

Make the two recommended cutoffs available to the planned Jev-first scan pipeline.

## Steps

- [x] Record the selected values in the configuration, evaluation, and scan specs.
- [x] Load the cutoffs in central settings and add the values to both environment files.
- [x] Test defaults, overrides, and rejection of invalid cutoff values.
- [x] Verify the evaluator can recompute from saved results and run `just test`.
- [x] Record the decision in both indexes and update the local task progress.

## Files touched

`.env.example`, local `.env`, `backend/app/core/config.py`, `backend/tests/test_config.py`,
the affected specs, local `TODO.md`, ADR 0014, this plan, and both indexes.

## Verification

Central settings resolved `0.70` and `0.05`. Offline recomputation of a copy of the saved report
returned the same recommendations. `just test` passed 111 offline tests.
