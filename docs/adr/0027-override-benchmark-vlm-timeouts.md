# ADR 0027: Override VLM timeouts for a benchmark run

- **Status:** Proposed
- **Date:** 2026-12-17
- **Plan:** [Plan 0027](../plan/0027-override-benchmark-vlm-timeouts.md)

## Context

Seven of twelve scans in the six-photo balanced run reached both VLM deadlines. The prior Qwen
standalone check measured 38.5 s at P95 against a 12 s fallback deadline in the benchmark.

## Decision

Add optional per-slot VLM deadline arguments to the held-out runner. Apply the same overrides
to both modes, show effective deadlines before billing confirmation, and save them in results.
Without arguments, use the configured runtime deadlines for the fixed-policy comparison.

## Alternatives considered

Process environment overrides already work. CLI arguments make the diagnostic settings visible
in the invocation and need no local settings edit. Raising runtime defaults would change the
latency policy used by the scan service.

## Consequences

A longer diagnostic run can recover slow provider responses and take more time per scan. Compare
its accuracy and latency only with runs using the same deadlines.
