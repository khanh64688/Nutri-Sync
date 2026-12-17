# ADR 0025: Run the balanced benchmark subset on demand

- **Status:** Proposed
- **Date:** 2026-12-17
- **Plan:** [Plan 0025](../plan/0025-run-the-balanced-benchmark-subset.md)

## Context

The benchmark has a six-image balanced subset for diagnostic checks. The fixed-policy comparison defaults to the full 30-image held-out split.

## Decision

Add `--balanced-subset` to the same runner and keep the full split as the default. Validate that the subset matches the current test records and contains one sample per angle and portion cell. Record the selection in results and give it a separate default output path.

## Alternatives considered

A second runner would duplicate policy, scoring, and billing controls. Replacing the default split would change the intended final benchmark.

## Consequences

Both selections use the same pipeline, thresholds, and paired design. The dry run computes call estimates from the selected sample count. Subset results are diagnostic.
