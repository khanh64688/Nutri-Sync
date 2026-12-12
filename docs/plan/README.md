# Implementation Plans

Each plan implements one ADR from [`docs/adr/`](../adr/). Write the ADR first, then the plan,
then implement (see [ADR 0001](../adr/0001-record-changes-with-adr-and-plan.md)).

## Rules

- File name: same number and slug as its ADR: `NNNN-<kebab-case-slug>.md`.
- Status: `Draft` → `In progress` → `Done` (or `Abandoned`, with the reason).
- Tick each step (`- [x]`) as it is completed during implementation; if the work deviates from
  the plan, update the plan rather than leaving it stale.
- Write in English.

## Template

```markdown
# Plan NNNN: <Title>

- **ADR:** [docs/adr/NNNN-<slug>.md](../adr/NNNN-<slug>.md)
- **Status:** Draft
- **Date:** YYYY-MM-DD

## Goal
One or two sentences: what is true when this is done.

## Steps
- [ ] Step 1
- [ ] Step 2

## Files touched
New / edited / deleted files.

## Verification
Tests to add or run (`just test`), manual checks, metrics. Note any step that needs billed API
calls (needs the user's OK first).

## Follow-ups
Anything deliberately left out.
```

## Index

| # | Title | Status |
| --- | --- | --- |
| [0001](0001-record-changes-with-adr-and-plan.md) | Record every change with an ADR, then a plan | Done |
| [0002](0002-gpt-6-luna-primary-gemini-fallback.md) | GPT-6 Luna as primary VLM, Gemini 3.8 Flash as fallback | Done |
| [0003](0003-per-slot-vlm-configuration.md) | Configure the primary and fallback VLM slots independently | Done |
| [0004](0004-uv-just-tooling-and-agents-guide.md) | uv + just for tooling, AGENTS.md as the single agent guide | Done |
| [0005](0005-jev-first-recognition-pipeline.md) | Adopt the Jev-first recognition pipeline | In progress |
| [0006](0006-architecture-specs-and-todo.md) | Architecture doc, component specs, and TODO.md replace the backlog | Done |
| [0007](0007-split-benchmark-tune-and-test.md) | Split the benchmark into 30 tuning and 30 test images | Done |
| [0008](0008-evaluation-scripts-vlm-check-and-jev-validation.md) | Evaluation scripts for the VLM check (TASK-1.4) and Jev validation (TASK-1.5) | Done |
| [0009](0009-qwen-primary-openai-fallback.md) | Qwen3.8 Flash primary VLM with OpenAI fallback | Done |
| [0010](0010-single-request-jev-check.md) | Single-request Jev check | Done |
| [0012](0012-luna-primary-qwen-fallback.md) | Use GPT-6 Luna as primary VLM with Qwen fallback | Done |
| [0013](0013-correct-benchmark-dish-labels.md) | Correct dish-label mismatches in the benchmark | Done |
| [0014](0014-save-jev-threshold-defaults.md) | Save the benchmark-tuned Jev thresholds | Done |
| [0015](0015-record-phase-one-evaluation-results.md) | Record the Phase 1 tuning results | Done |
