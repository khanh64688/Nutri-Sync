# Plan 0016: Draft the NutriSync course report in LaTeX

- **ADR:** [ADR 0016](../adr/0016-draft-nutrisync-course-report.md)
- **Status:** Done
- **Date:** 2026-12-14

## Goal

Deliver an editable LaTeX course report and a compiled PDF covering the current NutriSync research.

## Steps

- [x] Locate primary research sources and reconcile the saved results with the specifications.
- [x] Document the course report in the evaluation spec and draft the LaTeX source.
- [x] Adapt the student's linked UET graduation template for a course cover and preserve attribution.
- [x] Compile the report, inspect its layout and references, and verify the repository offline.
- [x] Update both indexes and record completion.

## Files touched

- `docs/report/` for LaTeX source and build instructions.
- `docs/specs/evaluation.md` for the course report and its scope.
- ADR and plan 0016 and their indexes.

## Verification

Compile using a Unicode LaTeX engine, count PDF pages, inspect the rendered layouts, reproduce tuning metrics from saved data, and run `just test`. No billed calls are needed.

The source archive built independently with Tectonic to a 40-page A4 PDF. The saved Jev sweep was reproduced from a copy and the offline suite passed all 111 selected tests.

## Follow-ups

The student supplies editable cover details. TASK-4.3 remains open until held-out results are available.
