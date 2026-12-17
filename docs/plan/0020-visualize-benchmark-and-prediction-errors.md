# Plan 0020: Visualize benchmark data and prediction errors

- **ADR:** [ADR 0020](../adr/0020-visualize-benchmark-and-prediction-errors.md)
- **Status:** Done
- **Date:** 2026-12-17

## Goal

Address the instructor's third comment in the Vietnamese report using reproducible charts, attributed photos, and analysis grounded in the recorded predictions.

## Steps

- [x] Update the evaluation spec and verify benchmark counts, prediction records, and photo attribution.
- [x] Add dataset visuals and categorized examples to the LaTeX report.
- [x] Compare the chart counts against the benchmark and saved predictions, run offline tests, and inspect the rebuilt PDF.
- [x] Update both indexes and record completion.

## Files touched

- `docs/specs/evaluation.md`, `docs/report/`, and the regenerated PDF.
- ADR and plan 0020 and their indexes.

## Verification

Recompute figures from benchmark 2.3.0 and archived tuning predictions, run `just test`, and compile and inspect the PDF. No billed calls.

The dataset chart matches all 60 records and the error chart matches all 30 outcomes per mode. The four displayed photos match the benchmark files, and their source and license links are embedded in the PDF. Tectonic compiled the 44-page illustrated report and all 129 offline tests passed.
