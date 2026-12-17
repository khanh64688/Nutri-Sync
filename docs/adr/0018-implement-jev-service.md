# ADR 0018: Implement the Jev recognition service

- **Status:** Proposed
- **Date:** 2026-12-14
- **Plan:** [Plan 0018](../plan/0018-implement-jev-service.md)

## Context

TASK-1.5 validated Jev question building, transport, and answer parsing under `evaluation/`.
TASK-1.6 needs a backend adapter that the benchmark and the future scan pipeline can share.
The tuning run recorded Jev P95 under 0.5 s for each call. TypeSafe exposes model aliases and
reports the actual version in each response (ADR 0008).

## Decision

- Move the TypeSafe client, question builders, and answer parsing into `jev_service.py`.
  The evaluation scripts use these same primitives so they can keep raw scores and sweep
  alternative thresholds offline.
- Expose two async, typed operations for photo and dish recognition, then portion and
  toppings for a selected dish. Classify food and topping presence at `0.5` or higher. Apply
  the configurable cutoffs from ADR 0014 to photo usability and dish confidence. TASK-1.7
  uses the results to decide scan routing.
- Give each Jev call a configurable 2-second default deadline, using the tuning latency as
  a starting point. Disable SDK retries. Preserve the benchmark's independent timeout.
- Keep `typesafe-sdk` pinned at `0.7.6`. Use the configured model alias and record the version
  reported by Jev. Expose failures to the caller as `JevServiceError`.

## Alternatives considered

Duplicating the benchmark's Jev code in the backend would let the two request formats drift.
Making the backend import evaluation code would couple scan requests to benchmark tooling.

## Consequences

The benchmark and backend share Jev request behaviour. The scan pipeline can use the service
without managing TypeSafe request details. TASK-1.7 owns retake and VLM hand-off decisions.
