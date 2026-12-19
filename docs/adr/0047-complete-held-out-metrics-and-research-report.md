# ADR 0047: Complete the held-out metrics and research report

- **Status:** Accepted
- **Date:** 2026-12-19
- **Plan:** [Plan 0047](../plan/0047-complete-held-out-metrics-and-research-report.md)

## Context

TASK-4.1 saved paired full and balanced-subset results. TASK-4.2 needs reproducible metrics
and figures, and TASK-4.3 needs an experimental-results document, course report and user guide.
The saved records include incomplete cost data for two fallback-provider attempts.

## Decision

Compute the final metrics offline from the existing, versioned paired results. Reuse the common
scoring and deterministic nutrition resolver. Validate the run against the test split and report
coverage, paired errors, per-class portion precision/recall, topping counts, route and stage
telemetry, costs, and signed error distributions. Generate reproducible publication figures
with Matplotlib as a development dependency. Preserve missing values and distinguish the
six-image diagnostic from the primary 30-image evaluation.

Publish a Vietnamese experimental-results document and update the user guide and course report
with verified numbers, charts, failure cases and the limits of catalogue-based references.

## Alternatives considered

A fresh paid run would introduce a different service condition without addressing the missing
analysis. Copying existing summaries alone would omit denominators, per-group MAE and error
distributions. Combining the overlapping diagnostic subset with the full split would double-count
observations.

## Consequences

The analysis can be reproduced without recognition calls. The completed Phase 4 artifacts
describe the saved benchmark, while independently weighed meals, physical-device timings and
provider-level JSON failure rates remain unverified.
