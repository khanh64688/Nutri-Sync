# ADR 0035: Update the course report with backend and held-out results

- **Status:** Accepted
- **Date:** 2026-12-18
- **Plan:** [Plan 0035](../plan/0035-update-course-report-with-backend-and-held-out-results.md)

## Context

The course report still describes the held-out run and backend integration as future work. The
repository now contains the saved 30-photo run, the balanced diagnostic run, and verified Phase 2
implementation and test results.

## Decision

Update the Vietnamese report and its English abstract with the completed backend status, saved
held-out results, and offline verification. Keep tuning, full held-out, and six-photo diagnostic
measurements distinct. Regenerate the editable report's PDF from the LaTeX sources.

## Alternatives considered

Replacing the tuning results would remove the evidence used to set the thresholds. Combining
the full split and the diagnostic subset would count some photos twice.

## Consequences

The report can be checked against saved artifacts offline. End-to-end latency and accuracy
against independently measured portions remain future evaluations.
