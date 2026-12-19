# ADR 0022: Add the held-out benchmark runner

- **Status:** Proposed
- **Date:** 2026-12-17
- **Plan:** [Plan 0022](../plan/0022-add-held-out-benchmark-runner.md)

## Context

TASK-4.1 requires a paired comparison on the 30 `test` photos with the Jev cutoffs chosen on `tune`.

## Decision

Run both modes through the same scan pipeline on identical prepared bytes, using the effective config fixed for the run. Compare first attempts, with retakes and failures counted in all-image metrics. Run directly at the service boundary so the runner is available before FastAPI. Save incremental JSON with the dataset version, thresholds, predictions, timing, usage, and cost coverage. Preview the plan and estimated calls before billed execution.

## Alternatives considered

Reusing the tuning sweep would select thresholds on the held-out data. Waiting for FastAPI would delay a recognition-level comparison that can use the existing service boundary.

## Consequences

The runner produces held-out recognition results and catalogue-based errors. HTTP, upload, persistence, and user confirmation latency require a later end-to-end evaluation.
