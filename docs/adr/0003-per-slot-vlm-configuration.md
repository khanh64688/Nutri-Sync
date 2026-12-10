# ADR 0003: Configure the primary and fallback VLM slots independently

- **Status:** Accepted
- **Date:** 2026-12-07 (recorded retroactively on 2026-12-08)
- **Plan:** [docs/plan/0003-per-slot-vlm-configuration.md](../plan/0003-per-slot-vlm-configuration.md)

## Context

After ADR 0002, only the primary provider was configurable (`VLM_PRIMARY_PROVIDER`); the
fallback was implicitly "the other provider", models were set per provider (`OPENAI_MODEL`,
`GEMINI_MODEL`), and `VLM_TIMEOUT_SECONDS` sounded like a whole-request limit although it
applied only to the primary call. This made it impossible to use two models from the same
provider (e.g. Luna → gpt-5-nano) or add a third provider without code changes, and the
timeout name was misleading.

## Decision

Each slot has its own provider, model and timeout:

```text
VLM_PRIMARY_PROVIDER=openai          VLM_FALLBACK_PROVIDER=gemini
VLM_PRIMARY_MODEL=gpt-6-luna         VLM_FALLBACK_MODEL=gemini-3.8-flash
VLM_PRIMARY_TIMEOUT_SECONDS=3.5      VLM_FALLBACK_TIMEOUT_SECONDS=4.0
```

- `OPENAI_MODEL`, `GEMINI_MODEL` and `VLM_TIMEOUT_SECONDS` are removed (no duplicate settings).
- API keys stay per provider (`OPENAI_API_KEY`, `GEMINI_API_KEY`); slots using the same
  provider share the key.
- Providers require an explicit `model_name`; a registry (`_PROVIDER_FACTORIES`) maps provider
  names to classes.
- Invalid configuration fails at startup: unknown provider, empty model, or a fallback
  identical to the primary while the fallback is enabled.
- Each timeout covers only its own call; worst case = primary + fallback timeout.

## Alternatives considered

- **Keep per-provider model settings as defaults alongside slot settings:** rejected — two
  settings for one value invite conflicts; the project has no deployments to stay compatible
  with.
- **One shared deadline for the whole request:** the fallback would get no time when the
  primary times out, so it would only help on fast errors.

## Consequences

- Changing the fallback model or provider is a `.env` edit; adding a provider is one class plus
  one registry entry.
- A typo in `.env` stops the backend at startup (intended).
- Constructor signature change: `GeminiProvider(...)` / `OpenAIProvider(...)` now need
  `model_name`; the engine argument `timeout_seconds` became `primary_timeout_seconds`.
