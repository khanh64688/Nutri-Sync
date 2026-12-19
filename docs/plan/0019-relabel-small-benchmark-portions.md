# Plan 0019: Relabel five benchmark portions as small

- **ADR:** [ADR 0019](../adr/0019-relabel-small-benchmark-portions.md)
- **Status:** Done
- **Date:** 2026-12-17

## Goal

Release the five revised benchmark labels and update the Vietnamese course report with the new distribution, offline scores, and supervisor feedback on contributions and hypotheses.

## Steps

- [x] Verify the photo-to-sample mapping and update the evaluation spec for version 2.3.0.
- [x] Apply the portion labels and recalculate reference calories and macronutrients.
- [x] Rescore the saved tuning responses and revise the LaTeX report, including feedback item 1.
- [x] Run offline tests, rebuild the PDF, and update the records.

## Files touched

- `evaluation/dataset/ground_truth.json`, `docs/specs/evaluation.md`, and the local TASK-0.2 note when available.
- Affected chapters and appendices in `docs/report/`, plus the regenerated local PDF.
- ADR and plan 0019 and their indexes.

## Verification

Audit label changes by filename, validate calories and macros for every sample, compare the offline re-score against the saved response set, run `just test`, and compile the report with Tectonic. No billed calls.

The audit verified all 60 nutrition references and limited changes to the five requested samples. The offline suite passed 129 tests. Tectonic compiled and the PDF inspection verified the 41-page A4 report.
