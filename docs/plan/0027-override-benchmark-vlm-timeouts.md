# Plan 0027: Override VLM timeouts for a benchmark run

- **ADR:** [ADR 0027](../adr/0027-override-benchmark-vlm-timeouts.md)
- **Status:** Done
- **Date:** 2026-12-17

## Goal

Run a diagnostic comparison with longer provider deadlines and capture the effective settings.

## Steps

- [x] Document the deadline options and the balanced diagnostic command.
- [x] Reproduce the timeout using fake providers and verify the CLI overrides in both modes.
- [x] Parse optional deadlines and use a benchmark engine configured with the overrides.
- [x] Run the balanced dry run and offline test suite.

## Files touched

`docs/specs/evaluation.md`, `evaluation/scripts/run_benchmark.py`,
`backend/tests/test_run_benchmark.py`, the ADR and plan indexes, and the local `TODO.md`.

## Verification

`just test` passed 150 tests and excluded one live test. The balanced dry run prepared six images
and displayed the 30 s and 60 s diagnostic deadlines. Live verification requires approval for
billed calls.
