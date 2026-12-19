# ADR 0034: Gate offline backend coverage

- **Status:** Accepted
- **Date:** 2026-12-18
- **Plan:** [Plan 0034](../plan/0034-gate-offline-backend-coverage.md)

## Context

TASK-2.5 calls for offline integration coverage of the meal flow and an 80% minimum for services
and endpoints. The default test suite already excludes billed live tests.

## Decision

Exercise the HTTP endpoints with real image preparation, scan routing, nutrition resolution, and
temporary SQLite storage. Fake the Jev and VLM provider responses at their external boundaries.
Add `just test-coverage` to report line and branch coverage for the backend services, HTTP API,
application startup, and meal persistence. Enforce an 80% combined threshold.

## Alternatives considered

Adding coverage to every test invocation would mix the development test loop with the coverage
gate. Measuring the whole repository would mix the backend target with evaluation tooling.

## Consequences

The coverage gate can run offline and reports the paths that still lack tests.
