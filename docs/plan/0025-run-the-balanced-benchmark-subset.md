# Plan 0025: Run the balanced benchmark subset on demand

- **ADR:** [ADR 0025](../adr/0025-run-the-balanced-benchmark-subset.md)
- **Status:** Done
- **Date:** 2026-12-17

## Goal

Enable the six-image benchmark selection without changing the default 30-image run.

## Steps

- [x] Document the flag, provenance checks, and output.
- [x] Implement subset loading, call estimates, and run metadata in the existing runner.
- [x] Verify both dry runs and the paired subset run with fake providers.
- [x] Update the ADR and plan indexes.

## Files touched

Evaluation spec, benchmark runner and tests, ADR and plan indexes.

## Verification

Run `just test`, `just eval-benchmark --dry-run`, and `just eval-benchmark --balanced-subset --dry-run`. Live calls require separate approval.

All 147 offline tests passed, including paired runs with fake providers on both selections.
The dry runs prepared 30 and six photos respectively and selected separate output paths.
