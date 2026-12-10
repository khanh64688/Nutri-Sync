# ADR 0002: GPT-6 Luna as primary VLM, Gemini 3.8 Flash as fallback

- **Status:** Superseded by ADR 0009
- **Date:** 2026-12-07 (recorded retroactively on 2026-12-08)
- **Plan:** [docs/plan/0002-gpt-6-luna-primary-gemini-fallback.md](../plan/0002-gpt-6-luna-primary-gemini-fallback.md)

## Context

The original design (PRD FR-03) used Gemini Flash as the primary VLM and GPT-4o-mini as the
fallback. The VLM only *recognizes* the dish, portion, components and toppings; calories come
from `nutrition_ref.json`. So the model needs good food recognition, reliable structured JSON,
low latency (3.5s budget) and low cost — not top-tier reasoning.

Price research (December 2026, mostly third-party sources; verify against official pages):

| Model | Input / 1M tokens | Output / 1M tokens | Notes |
| --- | --- | --- | --- |
| GPT-6 Luna | ~$0.10 | ~$0.50 | Cached input ~$0.01. Image token accounting not published. |
| Gemini 3.8 Flash | $0.375 | ~$1.875 (unconfirmed) | Input rises to $0.75 on 2027-01-01. |
| GPT-4o-mini | $0.15 | $0.60 | Reported retirement 2027-01-14; images are billed at very high token counts. |

With a ~4–5k-token prompt, ~1k image tokens and ~400 output tokens, rough per-scan costs:
Luna ~$0.0007 (≈$0.0003 with prompt caching), Gemini 3.8 Flash ~$0.002–0.003. Only Luna fits
the PRD target of ≤ $0.0008 per scan.

## Decision

- **Primary:** OpenAI `gpt-6-luna`. **Fallback:** Google `gemini-3.8-flash`.
- OpenAI request made compatible with newer reasoning models: no `temperature` (GPT-5+/GPT-6
  reject non-default values), GA `chat.completions.parse` instead of `beta`, optional
  `reasoning_effort` setting.
- The fallback call gets its own timeout (default 4.0s); previously it could hang without limit.

## Alternatives considered

- **Keep Gemini primary + GPT-4o-mini fallback:** ~3× over the cost target, and the fallback
  model is being retired.
- **Gemini Flash-Lite primary:** cheaper than Flash but still above the target.
- **gpt-5-nano primary:** cheap, but Luna is newer and was preferred; can still be tried via
  configuration (see ADR 0003).

## Consequences

- Only option that clearly fits the cost target; Gemini's January price increase matters little
  because it runs only on failures.
- Luna's price comes from third-party aggregators and its accuracy on Vietnamese food is
  unmeasured — TASK-1.4 / the benchmark must confirm both before relying on it.
- Worst-case latency is primary timeout + fallback timeout (3.5s + 4.0s = 7.5s), above the
  PRD's P95 ≤ 4.5s; acceptable only if the fallback path is rare.
- Switching back to an older OpenAI model would now run at its default temperature, not 0.2.
