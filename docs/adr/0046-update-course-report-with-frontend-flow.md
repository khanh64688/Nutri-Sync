# ADR 0046: Update the course report with the end-to-end product flow

- **Status:** Accepted
- **Date:** 2026-12-19
- **Plan:** [Plan 0046](../plan/0046-update-course-report-with-frontend-flow.md)

## Context

The course report describes the mobile interface as future work. Phase 3 now implements
photo capture, meal review and confirmation, and the daily journal. The user also requested
a flow diagram and detailed explanation.

## Decision

Update the Vietnamese report and English abstract to reflect the verified Phase 3 implementation.
Include a reusable end-to-end flow diagram in the design chapter and export it as a standalone
PDF. Explain the recognition branches, manual corrections, deterministic calculation, storage,
and journal read flow. Preserve the saved benchmark results and their evaluation limits.

## Alternatives considered

Only updating the status table would leave the original design and conclusion incomplete.
A diagram depicting only recognition would omit the implemented confirmation and journal flow.

## Consequences

The report describes the current implementation and its offline verification. Physical-device
and live end-to-end measurements remain pending. No application behaviour changes.
