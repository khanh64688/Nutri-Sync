# ADR 0028: Set scan model timeouts to 20 seconds

- **Status:** Accepted
- **Date:** 2026-12-17
- **Plan:** [Plan 0028](../plan/0028-set-scan-model-timeouts-to-20-seconds.md)

## Context

The scan pipeline and held-out benchmark use separate deadlines for Jev, VLM primary, and VLM
fallback. The earlier balanced run exhausted both VLM deadlines on seven of twelve scans.

## Decision

Set the default for each of the three deadlines to 20 seconds. Use the same values in the local
environment and template. This supersedes the timeout defaults in
[ADR 0012](0012-luna-primary-qwen-fallback.md).

## Alternatives considered

The benchmark CLI also supports per-run VLM overrides. Updating the shared settings applies the
requested deadlines to Jev and both VLM slots in ordinary runs.

## Consequences

The VLM can spend up to 40 seconds across both slots. Jev gets up to 20 seconds per request before
the pipeline applies its existing routing rules. Longer deadlines can increase scan latency.
