# Plan 0013: Correct dish-label mismatches in the benchmark

- **ADR:** [ADR 0013](../adr/0013-correct-benchmark-dish-labels.md)
- **Status:** Done
- **Date:** 2026-12-13

## Goal

Correct the dish-label mismatches found in the 60-image benchmark audit. Retain the 30-class
coverage and the existing sample IDs in each split.

## Steps

- [x] Record the replacement and attribution requirements in the evaluation spec.
- [x] Verify and install seven `tune` and seven `test` replacements.
- [x] Update the affected ground-truth records, topping annotations, and nutrition references.
- [x] Check dish coverage, split balance, duplicates, image preparation, and offline tests.
- [x] Add both records to the indexes.
- [x] Install the user-supplied photo for `SMP-018` and verify the final angle balance.

## Files touched

- `evaluation/dataset/ground_truth.json`, the split description, and the affected photo files
- `docs/specs/evaluation.md`, ADR 0013, this plan, and both indexes

## Verification

Visually compared the 14 replacements and their labels. Verified all 60 images prepare successfully,
the splits retain 30 dishes and 15 photos per view angle, and nutrition follows the catalogue.
`just test` passed 97 offline tests. The VLM dry run selected ten tuning samples, including all
three replacements for that run. The user will run the billed evaluation.
