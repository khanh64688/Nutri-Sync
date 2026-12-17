# Plan 0035: Update the course report with backend and held-out results

- **ADR:** [ADR 0035](../adr/0035-update-course-report-with-backend-and-held-out-results.md)
- **Status:** Done
- **Date:** 2026-12-18

## Steps

- [x] Update the report's evaluation scope and verify the saved full and diagnostic results.
- [x] Update the chapters, abstracts, and artifact references.
- [x] Rebuild and inspect the PDF and run offline tests.
- [x] Update the indexes and prepare the repository changes for the requested commit.

## Verification

The saved full run was rescored offline. The two modes had an intersection of 26 photos with
nutrition estimates and paired MAPE values of 18.78% and 18.91%. Tectonic built a 46-page A4 PDF.
The updated abstracts and results tables were checked in rendered pages. The offline suite passed
197 tests with 91.52% measured backend coverage.
