# Plan 0022: Add the held-out benchmark runner

- **ADR:** [ADR 0022](../adr/0022-add-held-out-benchmark-runner.md)
- **Status:** Done
- **Date:** 2026-12-17

## Goal

Complete the TASK-4.1 runner and verify that it preserves the held-out split and frozen thresholds.

## Steps

- [x] Specify the paired runner and result fields.
- [x] Implement the CLI, raw result persistence, and summary.
- [x] Exercise all 30 test photos in a dry run and verify the billed execution path with fake recognizers.
- [x] Update the task status and indexes.

## Files touched

Evaluation spec, benchmark script, justfile, offline benchmark tests, architecture and local task list.

## Verification

The 142-test offline suite passed, including a full paired run with fake providers. The dry run
prepared all 30 test photos at cutoffs 0.70 and 0.05. The live run awaits separate approval.
