# ADR 0007: Split the benchmark into 30 tuning and 30 test images

- **Status:** Accepted (2026-12-08, requested by the user)
- **Date:** 2026-12-08
- **Plan:** [docs/plan/0007-split-benchmark-tune-and-test.md](../plan/0007-split-benchmark-tune-and-test.md)
- **Refines:** [ADR 0005](0005-jev-first-recognition-pipeline.md) (which planned the Jev
  evaluation on all 60 images; the Jev-first decision itself is unchanged)

## Context

TASK-1.5 (Jev validation) chooses `JEV_DISH_MIN_SCORE` / `JEV_IMAGE_MIN_SCORE` from benchmark
results, and TASK-4.1 (final benchmark) then measures the finished system. As planned, both
used the same 60 images, so the final numbers would be measured on the data the thresholds were
tuned on. That makes them optimistic, especially the confident-wrong rate. Both tasks are
billed, and each run over 60 images costs twice as much as one over 30.

The dataset has exactly 2 images per dish (30 dishes). In every pair the first image is
45° / standard portion and the second is 90° / large portion.

## Decision

- Split `ground_truth.json` into two disjoint sets of **30 images, one per dish**, recorded in
  `evaluation/dataset/splits.json`:
  - **`tune`** — used only by TASK-1.5 (plus the extra non-food / blurry photos for the photo
    check). Thresholds are picked here.
  - **`test`** — used only by TASK-4.1 (both Jev-first and VLM-only), and the numbers in the
    TASK-4.3 report. Not looked at while tuning.
- Rule: walk the dish pairs in `ground_truth.json` order (SMP-001/002, SMP-003/004, …); for
  the 1st, 3rd, 5th, … pair `tune` takes the 45° / standard image, for the 2nd, 4th, … pair it
  takes the 90° / large image; `test` gets the other one. Each set therefore has 15 + 15 angles/portions and every dish once.
- `ground_truth.json` itself is unchanged (still 60 samples); the split is a separate file.

## Alternatives considered

- **Same 60 images for both tasks:** most data, but leaks tuning into the final result; would
  need a caveat in the report.
- **Same 30 images for both tasks:** halves cost but keeps the leak and wastes the other 30.
- **Random split:** could put both images of a dish in one set, or unbalance angle/portion.

## Consequences

- Billed cost of TASK-1.5 and TASK-4.1 roughly halves.
- The final numbers are honest (measured on unseen images), but noisier: one wrong image moves
  an accuracy by 3.3 points; the PRD's 80% top-1 target means at least 24/30 correct. The
  report must state the sample size.
- Within each set a dish appears once, so per-dish accuracy is not measurable; per-dish-type and
  overall figures still are.
- No `small` portion in either set (dataset limitation, unchanged).
