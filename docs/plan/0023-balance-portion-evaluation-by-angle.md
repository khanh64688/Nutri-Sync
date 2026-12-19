# Plan 0023: Balance portion evaluation by camera angle

- **ADR:** [ADR 0023](../adr/0023-balance-portion-evaluation-by-angle.md)
- **Status:** Done
- **Date:** 2026-12-17

## Goal

Give the current held-out portion evaluation an angle-balanced view while retaining the 30-image paired benchmark and existing references.

## Steps

- [x] Audit both splits and document their purpose and joint counts.
- [x] Add per-stratum portion counts and an equal-weight score to TASK-4.1.
- [x] Verify score weighting, retakes, empty strata, and dry-run counts offline.
- [x] Record the verification and update the indexes.

## Files touched

Evaluation spec, held-out runner, benchmark tests, local task list, and ADR and plan indexes.

## Verification

Run `just test` and the 30-image `just eval-benchmark --dry-run`. Verify the angle-only baseline from the current metadata. No live API calls.

All 143 offline tests passed. The dry run prepared 30 images and verified the angle-only
baseline at 25/30 raw and 33.3% balanced.
