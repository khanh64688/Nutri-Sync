# ADR 0024: Materialize a balanced portion subset

- **Status:** Proposed
- **Date:** 2026-12-17
- **Plan:** [Plan 0024](../plan/0024-materialize-balanced-portion-subset.md)

## Context

TASK-4.1 reports an equal-weight score from all held-out photos. The project also needs a ground-truth file containing a physically balanced selection of the existing photos.

## Decision

Create a separate JSON subset that copies the first record in each of the six angle and portion cells in the existing `test` order. Include the source version, split, and selection rule. Use existing photo paths and copy all label fields and provenance.

## Alternatives considered

Mixing `tune` and `test` would include images used for picking thresholds. Three `test` cells have a single photo each, so one per cell is the maximum for exact balance. The full held-out run continues to include all 30 photos.

## Consequences

The subset contains six photos with equal angle and portion representation. It is a diagnostic sample of the held-out split. The source labels and their measurement limitations carry over to the subset.
