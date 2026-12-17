# ADR 0020: Visualize benchmark data and prediction errors

- **Status:** Proposed
- **Date:** 2026-12-17
- **Plan:** [Plan 0020](../plan/0020-visualize-benchmark-and-prediction-errors.md)

## Context

The instructor requested benchmark illustrations and an explanation of the main prediction error categories in the course report.

## Decision

Add the joint angle and portion distribution for benchmark 2.3.0 and illustrate it with attributed benchmark images. Summarize the saved tuning outcomes by error category and illustrate the analysis with traceable examples. Report observations from the image and logs, plausible causes, and ways to verify them.

## Alternatives considered

Aggregate metrics alone hide which fields fail. Example images alone cannot show how often each type occurred on the tuning set.

## Consequences

The report will show category frequencies from saved responses and allow readers to inspect selected cases. These observations support targeted checks on a future held-out run.
