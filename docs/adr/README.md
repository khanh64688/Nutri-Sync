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
| [0011](0011-configure-engineering-skills.md) | Configure Matt Pocock’s engineering skills | Accepted |
| [0012](0012-luna-primary-qwen-fallback.md) | Use GPT-6 Luna as primary VLM with Qwen fallback | Accepted. Timeout defaults superseded by ADR 0028. |
| [0013](0013-correct-benchmark-dish-labels.md) | Correct dish-label mismatches in the benchmark | Accepted |
| [0014](0014-save-jev-threshold-defaults.md) | Save the benchmark-tuned Jev thresholds | Accepted |
| [0015](0015-record-phase-one-evaluation-results.md) | Record the Phase 1 tuning results | Accepted |
| [0016](0016-draft-nutrisync-course-report.md) | Draft the NutriSync course report in LaTeX | Proposed |
| [0017](0017-escape-report-cover-class-code.md) | Escape the report cover class code | Proposed |
| [0018](0018-implement-jev-service.md) | Implement the Jev recognition service | Proposed |
| [0019](0019-relabel-small-benchmark-portions.md) | Relabel five benchmark portions as small | Proposed |
| [0020](0020-visualize-benchmark-and-prediction-errors.md) | Visualize benchmark data and prediction errors | Proposed |
| [0021](0021-implement-scan-pipeline.md) | Implement scan orchestration | Proposed |
| [0022](0022-add-held-out-benchmark-runner.md) | Add the held-out benchmark runner | Proposed |
| [0023](0023-balance-portion-evaluation-by-angle.md) | Balance portion evaluation by camera angle | Proposed |
| [0024](0024-materialize-balanced-portion-subset.md) | Materialize a balanced portion subset | Proposed |
| [0025](0025-run-the-balanced-benchmark-subset.md) | Run the balanced benchmark subset on demand | Proposed |
| [0026](0026-report-implemented-scan-pipeline.md) | Report the implemented scan pipeline | Proposed |
| [0027](0027-override-benchmark-vlm-timeouts.md) | Override VLM timeouts for a benchmark run | Proposed |
| [0028](0028-set-scan-model-timeouts-to-20-seconds.md) | Set scan model timeouts to 20 seconds | Accepted |
| [0029](0029-implement-deterministic-nutrition-resolver.md) | Implement the deterministic nutrition resolver | Accepted |
| [0030](0030-normalize-uploads-to-jev-jpeg.md) | Normalize uploads to Jev-compatible JPEG | Accepted |
| [0031](0031-implement-meal-scan-api.md) | Implement the meal scan API | Accepted |
| [0032](0032-manage-local-backend-with-just.md) | Manage the local backend with just | Accepted |
| [0033](0033-persist-meals-and-run-postgres-in-compose.md) | Persist meals and run PostgreSQL in Compose | Accepted |
| [0034](0034-gate-offline-backend-coverage.md) | Gate offline backend coverage | Accepted |
| [0035](0035-update-course-report-with-backend-and-held-out-results.md) | Update the course report with backend and held-out results | Accepted |
| [0036](0036-add-docker-compose-just-recipes.md) | Add Docker Compose recipes to just | Accepted |
| [0037](0037-publish-postgres-on-loopback.md) | Publish PostgreSQL on loopback | Accepted |
| [0038](0038-centralize-compose-database-settings.md) | Centralize Compose database settings | Accepted |
| [0039](0039-share-postgres-password-setting.md) | Share the PostgreSQL password setting | Accepted |
| [0040](0040-bootstrap-mobile-web-frontend.md) | Bootstrap the mobile web frontend | Proposed |
| [0041](0041-add-frontend-just-recipe.md) | Add the frontend development command to just | Accepted |
| [0042](0042-containerize-frontend-and-proxy-api.md) | Containerize the frontend and proxy the meal API | Accepted |
| [0043](0043-implement-camera-capture-and-scan.md) | Implement camera capture and scan submission | Proposed |
| [0044](0044-implement-meal-review-and-confirmation.md) | Implement meal review and confirmation | Proposed |
| [0045](0045-implement-daily-meal-dashboard.md) | Implement the daily meal dashboard | Proposed |
| [0046](0046-update-course-report-with-frontend-flow.md) | Update the course report with the end-to-end product flow | Accepted |
| [0047](0047-complete-held-out-metrics-and-research-report.md) | Complete the held-out metrics and research report | Accepted |
| [0048](0048-finalize-submission-report-and-html-presentation.md) | Finalize the submission report and HTML presentation | Accepted |
| [0049](0049-prepare-five-minute-speaking-script.md) | Prepare the five-minute presentation script | Accepted |
