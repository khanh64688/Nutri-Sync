# Architecture Decision Records (ADR)

Every change to NutriSync starts here (see [ADR 0001](0001-record-changes-with-adr-and-plan.md)):
**ADR first → plan in [`docs/plan/`](../plan/) → implement.**

## Rules

- File name: `NNNN-<kebab-case-slug>.md`, numbered sequentially (`0001`, `0002`, ...). Never
  reuse or renumber.
- The matching plan uses the **same number and slug** in `docs/plan/`.
- Status: `Proposed` → `Accepted` (decision agreed with the user) → optionally
  `Superseded by ADR NNNN` or `Deprecated`. Don't delete or rewrite old ADRs — supersede them
  with a new one and update the old one's status line.
- Keep it short; a small change can have a few-line ADR. Write in English.

## Template

```markdown
# ADR NNNN: <Title>

- **Status:** Proposed
- **Date:** YYYY-MM-DD
- **Plan:** [docs/plan/NNNN-<slug>.md](../plan/NNNN-<slug>.md)

## Context
What problem or need prompted this? What constraints apply (PRD targets, cost, latency, data)?

## Decision
What we will do.

## Alternatives considered
Other options and why they were not chosen.

## Consequences
Positive and negative effects, risks, follow-ups.
```

## Index

| # | Title | Status |
| --- | --- | --- |
| [0001](0001-record-changes-with-adr-and-plan.md) | Record every change with an ADR, then a plan, before implementing | Accepted |
| [0002](0002-gpt-6-luna-primary-gemini-fallback.md) | GPT-6 Luna as primary VLM, Gemini 3.8 Flash as fallback | Superseded by ADR 0009 |
| [0003](0003-per-slot-vlm-configuration.md) | Configure the primary and fallback VLM slots independently | Accepted |
| [0004](0004-uv-just-tooling-and-agents-guide.md) | uv + just for tooling, AGENTS.md as the single agent guide | Accepted |
| [0005](0005-jev-first-recognition-pipeline.md) | Jev-first recognition pipeline with VLM fallback | Accepted |
| [0006](0006-architecture-specs-and-todo.md) | Architecture doc, component specs, and TODO.md replace the backlog | Accepted |
| [0007](0007-split-benchmark-tune-and-test.md) | Split the benchmark into 30 tuning and 30 test images | Accepted |
| [0008](0008-evaluation-scripts-vlm-check-and-jev-validation.md) | Evaluation scripts for the VLM check (TASK-1.4) and Jev validation (TASK-1.5) | Proposed |
| [0009](0009-qwen-primary-openai-fallback.md) | Qwen3.8 Flash primary VLM with OpenAI fallback | Slot defaults superseded by ADR 0012 |
| [0010](0010-single-request-jev-check.md) | Single-request Jev check | Proposed |
| [0012](0012-luna-primary-qwen-fallback.md) | Use GPT-6 Luna as primary VLM with Qwen fallback | Accepted |
| [0013](0013-correct-benchmark-dish-labels.md) | Correct dish-label mismatches in the benchmark | Accepted |
| [0014](0014-save-jev-threshold-defaults.md) | Save the benchmark-tuned Jev thresholds | Accepted |
| [0015](0015-record-phase-one-evaluation-results.md) | Record the Phase 1 tuning results | Accepted |
