# Plan 0049: Prepare the five-minute presentation script

- **ADR:** [ADR 0049](../adr/0049-prepare-five-minute-speaking-script.md)
- **Status:** Done
- **Date:** 2026-12-19

## Goal

Prepare a rehearsal-ready Vietnamese speaking script synchronized with all 17 presentation slides.

## Steps

- [x] Read the existing slide titles and confirm the reported benchmark metrics.
- [x] Write and time the script, with a spoken passage and optional visual cue per slide.
- [x] Verify the 300-second timing budget, slide coverage, and numeric accuracy.
- [x] Link the script from the report README, run offline verification, and update the indexes.

## Verification

- All 17 section titles match the HTML slide order. The script has 17 spoken passages and the
  cumulative timings total 300 seconds. Benchmark and cost values were checked against the
  saved metrics.
- The spoken passages contain 913 space-separated Vietnamese words, approximately 183 per
  minute before accounting for the pronunciation of numerals. Actual delivery time depends on
  speaking pace.
- `just test` passed all 212 offline tests, with one live test deselected.
