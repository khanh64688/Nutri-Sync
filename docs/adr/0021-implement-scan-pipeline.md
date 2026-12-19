# ADR 0021: Implement scan orchestration

- **Status:** Proposed
- **Date:** 2026-12-17
- **Plan:** [Plan 0021](../plan/0021-implement-scan-pipeline.md)

## Context

TASK-1.7 connects the implemented Jev service and VLM engine through the policy in ADR 0005.

## Decision

Add typed recognition outcomes and stage telemetry to a reusable async pipeline. Use the Jev service's decisions under the configured thresholds, short-circuit retakes, and fall back to VLM on uncertainty or service failure. Validate catalogue IDs and keep unsupported names separate from supported results. Send the rejected dish as context on an explicit rescan. Preserve timing and token coverage for benchmarking.

## Alternatives considered

Routing in the HTTP endpoint would couple inference to persistence and prevent a direct benchmark.

## Consequences

The benchmark can exercise the same recognition path as a future HTTP endpoint. Pipeline callers own image preparation and resource cleanup. Missing usage remains visible in telemetry.
