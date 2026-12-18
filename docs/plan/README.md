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
| [0011](0011-configure-engineering-skills.md) | Configure Matt Pocock’s engineering skills | In progress |
| [0012](0012-luna-primary-qwen-fallback.md) | Use GPT-6 Luna as primary VLM with Qwen fallback | Done |
| [0013](0013-correct-benchmark-dish-labels.md) | Correct dish-label mismatches in the benchmark | Done |
| [0014](0014-save-jev-threshold-defaults.md) | Save the benchmark-tuned Jev thresholds | Done |
| [0015](0015-record-phase-one-evaluation-results.md) | Record the Phase 1 tuning results | Done |
| [0016](0016-draft-nutrisync-course-report.md) | Draft the NutriSync course report in LaTeX | Done |
| [0017](0017-escape-report-cover-class-code.md) | Escape the report cover class code | Done |
| [0018](0018-implement-jev-service.md) | Implement the Jev recognition service | Done |
| [0019](0019-relabel-small-benchmark-portions.md) | Relabel five benchmark portions as small | Done |
| [0020](0020-visualize-benchmark-and-prediction-errors.md) | Visualize benchmark data and prediction errors | Done |
| [0021](0021-implement-scan-pipeline.md) | Implement scan orchestration | Done |
| [0022](0022-add-held-out-benchmark-runner.md) | Add the held-out benchmark runner | Done |
| [0023](0023-balance-portion-evaluation-by-angle.md) | Balance portion evaluation by camera angle | Done |
| [0024](0024-materialize-balanced-portion-subset.md) | Materialize a balanced portion subset | Done |
| [0025](0025-run-the-balanced-benchmark-subset.md) | Run the balanced benchmark subset on demand | Done |
| [0026](0026-report-implemented-scan-pipeline.md) | Report the implemented scan pipeline | Done |
| [0027](0027-override-benchmark-vlm-timeouts.md) | Override VLM timeouts for a benchmark run | Done |
| [0028](0028-set-scan-model-timeouts-to-20-seconds.md) | Set scan model timeouts to 20 seconds | Done |
| [0029](0029-implement-deterministic-nutrition-resolver.md) | Implement the deterministic nutrition resolver | Done |
| [0030](0030-normalize-uploads-to-jev-jpeg.md) | Normalize uploads to Jev-compatible JPEG | Done |
| [0031](0031-implement-meal-scan-api.md) | Implement the meal scan API | Done |
| [0032](0032-manage-local-backend-with-just.md) | Manage the local backend with just | Done |
| [0033](0033-persist-meals-and-run-postgres-in-compose.md) | Persist meals and run PostgreSQL in Compose | Done |
| [0034](0034-gate-offline-backend-coverage.md) | Gate offline backend coverage | Done |
| [0035](0035-update-course-report-with-backend-and-held-out-results.md) | Update the course report with backend and held-out results | Done |
| [0036](0036-add-docker-compose-just-recipes.md) | Add Docker Compose recipes to just | Done |
| [0037](0037-publish-postgres-on-loopback.md) | Publish PostgreSQL on loopback | Done |
| [0038](0038-centralize-compose-database-settings.md) | Centralize Compose database settings | Done |
| [0039](0039-share-postgres-password-setting.md) | Share the PostgreSQL password setting | Done |
| [0040](0040-bootstrap-mobile-web-frontend.md) | Bootstrap the mobile web frontend | Done |
| [0041](0041-add-frontend-just-recipe.md) | Add the frontend development command to just | Done |
| [0042](0042-containerize-frontend-and-proxy-api.md) | Containerize the frontend and proxy the meal API | Done |
