# Plan 0047: Complete the held-out metrics and research report

- **ADR:** [ADR 0047](../adr/0047-complete-held-out-metrics-and-research-report.md)
- **Status:** Done
- **Date:** 2026-12-19

## Goal

Complete TASK-4.2 and TASK-4.3 from the saved benchmark, with reproducible charts, numerical
evidence, a research report and user guidance.

## Steps

- [x] Inspect saved benchmark records, existing scoring helpers, report and requirements.
- [x] Specify offline scoring, denominators, charts and source validation.
- [x] Add the development plotting dependency, chart generator and targeted offline tests.
- [x] Generate and inspect charts and the machine-readable metrics for both saved runs.
- [x] Write `docs/EXPERIMENTAL_RESULTS.md`, update the README user guide and course report.
- [x] Rebuild and inspect the report PDF, run offline tests, and mark tasks and indexes complete.

## Files touched

Evaluation spec, spec and architecture indexes; `evaluation/scripts/generate_report_charts.py`,
`evaluation/charts/`, `backend/tests/test_report_charts.py`, `pyproject.toml`, `uv.lock`, `justfile`,
`docs/EXPERIMENTAL_RESULTS.md`, `docs/report/`, `README.md`, `AGENTS.md`, and local `TODO.md`.

## Verification

- `just report-charts` verified the full 30-photo and six-photo diagnostic runs against benchmark
  2.3.0, reproduced the saved runner scores and exported five PNG figures, matching PDF figures,
  and `metrics.json`. The full-run cost lower bound, 26-photo paired estimate subset, portion
  confusion and confident-wrong Jev cases were checked against the per-image records.
- `just test` and `just test-coverage` passed 212 offline tests (one live test deselected),
  including seven new report tests. Combined backend coverage was 92.01% (80% gate passed).
- Tectonic compiled the updated 54-page A4 course report. The rendered pages and exported
  charts were inspected, and bibliography, figures and tables were rebuilt.
- No paid model calls were made. The saved TASK-4.1 input files were preserved.

## Follow-ups

The primary test set includes only 30 photos with catalogue-derived nutrition labels.
Physical-device end-to-end measurements, independently weighed portions, and provider-level
JSON parse error telemetry are future research rather than completed benchmark claims.
