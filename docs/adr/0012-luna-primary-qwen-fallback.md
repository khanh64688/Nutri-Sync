# ADR 0012: Use GPT-6 Luna as primary VLM with Qwen fallback

- **Status:** Accepted. Timeout defaults superseded by ADR 0028.
- **Date:** 2026-12-13
- **Plan:** [Plan 0012](../plan/0012-luna-primary-qwen-fallback.md)

## Context

Both providers returned valid results on the same 10 tuning photos. GPT-6 Luna correctly identified
6 dishes with an 8.70 s P95. Qwen3.8 Flash correctly identified 4 dishes with a 38.48 s P95.
Luna was faster on every photo. The small tuning set gives an initial configuration for evaluation.

## Decision

Use OpenAI GPT-6 Luna as the primary with a 10 s timeout. Enable Qwen3.8 Flash as the fallback
with its own 12 s timeout. Apply these settings to runtime defaults and the environment template.
Use the model's default reasoning effort. This supersedes the slot defaults in
[ADR 0009](0009-qwen-primary-openai-fallback.md).

## Alternatives considered

Keeping Qwen first adds waiting before Luna on slow calls. A longer Qwen timeout could recover
more results at the cost of a longer wait when both slots run.

## Consequences

The model calls have a combined timeout budget of 22 s. Only 2 of the 10 Qwen calls finished
within the new fallback budget. The [PRD](../PRD_NutriSync_Phase1.md) targets 4.5 s P95 for the full
scan. Assess production latency and cost with the Jev-first path in the full pipeline.
