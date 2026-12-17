# Plan 0034: Gate offline backend coverage

- **ADR:** [ADR 0034](../adr/0034-gate-offline-backend-coverage.md)
- **Status:** Done
- **Date:** 2026-12-18

## Steps

- [x] Specify the integration seam and coverage scope.
- [x] Add the coverage command and measure a baseline.
- [x] Add offline flow tests using scripted providers and address gaps found in the report.
- [x] Verify the coverage gate and `just test`. Update the task progress and indexes.

## Verification

Both commands passed 197 offline tests. Combined line and branch coverage rose from 88.26% to
91.52%, with services at 92.18% and the API at 93.62%. Every measured file reached at least 80%
combined coverage.
