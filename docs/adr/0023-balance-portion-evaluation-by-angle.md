# ADR 0023: Balance portion evaluation by camera angle

- **Status:** Proposed
- **Date:** 2026-12-17
- **Plan:** [Plan 0023](../plan/0023-balance-portion-evaluation-by-angle.md)

## Context

Benchmark 2.3.0 strongly associates camera angle with the assigned portion. It has all six combinations on `test`. Two combinations are absent on `tune`. The records lack independent serving measurements for systematic relabeling.

## Decision

Keep the existing photos, labels, and split membership. Add an evaluation view that gives the six joint angle and reference-portion strata equal weight. Report each stratum's counts alongside the original all-image accuracy. Apply this score after the fixed-policy held-out run. Return no balanced score when any required stratum is empty.

## Alternatives considered

Downsampling to one image per stratum would discard 24 held-out images. Relabeling for balance alone would change the reference without evidence. Repartitioning would reuse threshold-tuning photos in the final test.

## Consequences

The score controls the observed stratum imbalance without additional API calls. Sparse strata still have high uncertainty. Reference labels still describe the benchmark rather than measured portions.
