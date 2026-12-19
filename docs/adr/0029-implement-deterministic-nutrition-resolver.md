# ADR 0029: Implement the deterministic nutrition resolver

- **Status:** Accepted
- **Date:** 2026-12-17
- **Plan:** [Plan 0029](../plan/0029-implement-deterministic-nutrition-resolver.md)

## Context

TASK-2.2 needs one catalogue calculation for scan estimates and portion corrections. The
evaluation scripts currently maintain a separate calorie-only calculation.

## Decision

Resolve a typed dish and topping selection using the catalogue. A caller may supply a confirmed
portion to recalculate using the existing selection. Return the calorie range, macros, weight,
and topping options for supported dishes. Unsupported dishes carry the existing name when
available and the message saying calories are unsupported. Reuse the resolver in evaluation.

## Alternatives considered

Keeping a separate benchmark formula would require maintaining the calorie calculation in two
places. Re-running recognition for portion corrections would add provider latency and cost.

## Consequences

The resolver can run offline on the recognition output. A portion change scales the base serving
and preserves the selected topping amounts. The future confirm endpoint can call the same service.
