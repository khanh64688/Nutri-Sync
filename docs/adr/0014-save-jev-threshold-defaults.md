# ADR 0014: Save the benchmark-tuned Jev thresholds

- **Status:** Accepted
- **Date:** 2026-12-13
- **Plan:** [Plan 0014](../plan/0014-save-jev-threshold-defaults.md)

## Context

The TASK-1.5 sweep on 30 tuning photos recommended a dish confidence cutoff of `0.70`.
At that cutoff the simulated Jev-first route reached 80% dish accuracy, handed off 16 of 30
photos, and recorded no confident Jev misclassifications. The usability sweep recommended
`0.05` with one false retake among the 30 tuning photos.
The run recorded one failed scan and did not yield a mean cost per scan.

## Decision

Set `JEV_DISH_MIN_SCORE=0.70` and `JEV_IMAGE_MIN_SCORE=0.05` in the environment template and use
the same defaults in central settings. Accept environment overrides in the inclusive range
`0.0` to `1.0`. The planned scan pipeline will read the dish cutoff for VLM hand-offs and the
usability cutoff for retakes.

## Alternatives considered

Keeping the cutoffs only in the evaluation report would require the scan pipeline to recover
the initial configuration from a local result file.

## Consequences

The evaluation command still sweeps its full ranges. The cutoffs are initial values from the
tuning split. TASK-4.1 will assess accuracy, latency, and cost on the held-out split.
