# ADR 0019: Relabel five benchmark portions as small

- **Status:** Proposed
- **Date:** 2026-12-17
- **Plan:** [Plan 0019](../plan/0019-relabel-small-benchmark-portions.md)

## Context

Benchmark 2.2.0 has no small portions and its angle labels almost perfectly predict the assigned portion. Five photos have been identified for a small-portion label. The course report also needs explicit project contributions and research hypotheses.

## Decision

Publish benchmark 2.3.0 with the five specified small portions and the corresponding catalogue-based nutrition references. Retain sample IDs, dishes, toppings, angles, and split membership. Preserve the original model responses and historical scores. Rescore the saved tuning responses against the revised labels offline for the course report and quantify the remaining angle association. Add the requested contributions and hypotheses to the introduction.

## Alternatives considered

Changing labels based on model outputs would compromise the evaluation. Recalling hosted models would add cost and is unnecessary for rescoring identical photos. Independently measured servings across angles require a separate collection effort.

## Consequences

The benchmark contains examples of all three portions. Scores that depend on portion labels use a new benchmark version. Gap analysis can quantify the leftover association, while real-serving accuracy and held-out performance still require additional evidence.
