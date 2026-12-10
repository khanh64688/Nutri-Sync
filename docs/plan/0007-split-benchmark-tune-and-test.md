# Plan 0007: Split the benchmark into 30 tuning and 30 test images

- **ADR:** [docs/adr/0007-split-benchmark-tune-and-test.md](../adr/0007-split-benchmark-tune-and-test.md)
- **Status:** Done
- **Date:** 2026-12-08

## Goal

TASK-1.5 tunes on 30 images and TASK-4.1 measures on 30 different images, both read from one
committed split file that tests keep valid.

## Steps

- [x] Create `evaluation/dataset/splits.json` (`tune` / `test`, 30 `sample_id`s each) using the
      rule in ADR 0007.
- [x] Add split checks to `backend/tests/test_ground_truth.py`: 30 + 30, disjoint, together all
      60 samples, each dish once per set, 15/15 view angles per set.
- [x] Update the evaluation spec (dataset, splits, scripts, sample-size note).
- [x] Update plan 0005 Part B, `docs/architecture.md`, `AGENTS.md`, the PRD (risk + acceptance
      criterion) and `TODO.md` (TASK-1.5, TASK-4.1).
- [x] Add ADR and plan to the index tables.

## Files touched

- New: `evaluation/dataset/splits.json`, this plan, ADR 0007.
- Edited: `backend/tests/test_ground_truth.py`, `docs/specs/evaluation.md`,
  `docs/plan/0005-jev-first-recognition-pipeline.md`, `docs/architecture.md`, `AGENTS.md`,
  `docs/PRD_NutriSync_Phase1.md`, `docs/adr/README.md`, `docs/plan/README.md`, `TODO.md` (local).

## Verification

- `just test` passes, including the new split checks. No billed calls.

## Follow-ups

- The TASK-1.5 and TASK-4.1 scripts (not written yet) must read `splits.json` and refuse to run
  on the other set.
