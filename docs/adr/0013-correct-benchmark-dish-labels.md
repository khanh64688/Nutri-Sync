# ADR 0013: Correct dish-label mismatches in the benchmark

- **Status:** Accepted
- **Date:** 2026-12-13
- **Plan:** [Plan 0013](../plan/0013-correct-benchmark-dish-labels.md)

## Context

The first 10 `tune` photos include `SMP-013`, `SMP-017`, and `SMP-020`. Their images conflict
with the assigned labels for bún chả Hà Nội, mì xào bò rau cải, and hủ tiếu khô thập cẩm.
The visual audit also found mismatches in the rest of `tune` and in `test`. This makes saved
dish accuracy unreliable as a baseline for tuning.

## Decision

Replace mismatched photos in both splits with documented photographs of the intended dishes.
Keep the sample ID, dish ID, and split assignment. Record the image source, reuse terms, and any editing.
Annotate the view angle from the photo independently of the benchmark portion.
Use visible or source-supported ingredients for topping labels and compute nutrition from the
catalogue using the recorded benchmark portion.

## Alternatives considered

- Relabel the current photos. This would leave missing dishes and duplicate categories in the splits.
- Drop the samples. This would shrink the fixed sets and remove classes from the benchmark.

## Consequences

Version `2.2.0` contains seven replacements in `tune` and seven in `test`. Predictions for the old
photos belong to the earlier dataset revision. The portion and nutrition references use the
benchmark's catalogue-based method. The user supplied the oblique mì xào bò photo for `SMP-018`.
The angle audit also corrected `SMP-039` to overhead. The two corrections preserve 15 photos per
angle in the test split.
