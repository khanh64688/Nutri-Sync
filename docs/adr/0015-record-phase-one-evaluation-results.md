# ADR 0015: Record the Phase 1 tuning results

- **Status:** Accepted
- **Date:** 2026-12-13
- **Plan:** [Plan 0015](../plan/0015-record-phase-one-evaluation-results.md)

## Context

The VLM smoke check and the Jev threshold sweep ran against benchmark version `2.2.0`.
These runs support the start of the Jev service and scan pipeline.

## Decision

Record TASK-1.4 and TASK-1.5 as complete. Preserve the two latest engine reports and use the
initial thresholds from [ADR 0014](0014-save-jev-threshold-defaults.md) in the planned pipeline.

- [TASK-1.4](../../evaluation/results/vlm_standalone.json) parsed and correctly classified 10 of 10 tuning photos with Luna. VLM P95 was
  7.89 s and the mean estimated cost was USD 0.000915 per scan.
- [TASK-1.5](../../evaluation/results/jev_vs_vlm.json) used 30 tuning photos and six photo-quality examples. Jev `jev-1.14.0` achieved
  66.7% top-1 and 86.7% top-3 accuracy. At the chosen `0.70` dish cutoff, the simulation
  achieved 80% dish accuracy, 53.3% VLM hand-off, 0% confidently wrong Jev acceptances, and
  9.04 s P95. One scan failed. Eight lower cutoffs have cost estimates, and the selected cutoff
  has an unavailable mean cost.

## Alternatives considered

Repeating paid tuning runs before starting the service would add calls. The current reports
already establish defaults and expose the latency and cost measurements that need follow-up.

## Consequences

TASK-1.6 can reuse the evaluated Jev client and question builders. TASK-1.7 can apply the
stored thresholds. TASK-4.1 will measure the full pipeline on the held-out set.
