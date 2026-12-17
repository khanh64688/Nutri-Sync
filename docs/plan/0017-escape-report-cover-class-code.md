# Plan 0017: Escape the report cover class code

- **ADR:** [ADR 0017](../adr/0017-escape-report-cover-class-code.md)
- **Status:** Done
- **Date:** 2026-12-14

## Goal

Compile the populated report with the standalone Windows installation of Tectonic.

## Steps

- [x] Document and apply the LaTeX text escape in the cover.
- [x] Compile the PDF and check the output and offline suite.
- [x] Update the indexes.

## Files touched

- `docs/report/README.md` and `docs/report/cover-info.tex`.
- ADR and plan 0017 and their indexes.

## Verification

Compile `main.tex` with the installed executable and verify the PDF with `pdfinfo`. Run `just test` offline.

Tectonic 0.17.0 compiled the populated report to a 40-page A4 PDF. All 111 offline tests passed.
