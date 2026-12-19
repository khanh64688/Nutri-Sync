# Plan 0048: Finalize the submission report and HTML presentation

- **ADR:** [ADR 0048](../adr/0048-finalize-submission-report-and-html-presentation.md)
- **Status:** Done
- **Date:** 2026-12-19

## Goal

Deliver a final submission PDF and an offline, browser-ready presentation for the course defense.

## Steps

- [x] Review the report, cover information, component specs, benchmark records and references.
- [x] Correct report wording and metadata, add the measured per-route cost analysis, and check consistency.
- [x] Author a self-contained 16:9 HTML presentation covering design, research protocol, results, cost and limitations.
- [x] Rebuild and visually inspect the PDF and verify the HTML deck's render, navigation and print layout.
- [x] Run the offline tests and update the documentation indexes.

## Files touched

`docs/report/` report sources, PDF and `presentation.html`; report and ADR/plan indexes. The
evaluation spec already describes the saved evidence and needs no behaviour changes.

## Verification

- Cross-checked the saved per-image cost sums and final benchmark numbers. Updated the
  submission title, author metadata, status wording and direct reference links.
- Tectonic rebuilt the 54-page A4 PDF without LaTeX warnings. Inspected rendered pages,
  including the cover, final charts, per-route cost discussion, conclusion and references.
- Chromium rendered each of the 17 HTML slides without text overflow, missing images,
  network resource requests or JavaScript errors. Keyboard navigation, jump selector, speaker
  notes, fullscreen, and a narrow viewport passed. The print result has 17 landscape 16:9 pages.
- `just test` passed 212 offline tests with one live test deselected. No billed calls were made.
