# ADR 0009 — Qwen primary VLM with OpenAI fallback

- **Status:** Slot defaults superseded by [ADR 0012](0012-luna-primary-qwen-fallback.md)
- **Date:** 2026-12-10
- **Plan:** [Plan 0009](../plan/0009-qwen-primary-openai-fallback.md)

## Context

NutriSync needs to use an existing Alibaba Cloud Model Studio credential for Qwen3.8 Flash and use OpenAI when the primary VLM fails. The VLM recognizes food photos within per-slot timeouts, and the application validates each result against `VLMMealAnalysis`.

## Decision

- Default the primary slot to `qwen:qwen3.8-flash` and the fallback slot to `openai:gpt-6-luna`, with the existing 3.5 s and 4.0 s budgets. Keep Gemini selectable via the provider registry. This supersedes the model ordering in [ADR 0002](0002-gpt-6-luna-primary-gemini-fallback.md).
- Use the existing async OpenAI SDK against the Model Studio Chat Completions endpoint. Configure `DASHSCOPE_API_KEY` and `DASHSCOPE_BASE_URL` separately from OpenAI settings. Default to the supported Singapore endpoint and allow the endpoint to be set to match the key's region and workspace. [Model Studio API compatibility](https://www.alibabacloud.com/help/en/model-studio/compatibility-of-openai-with-dashscope)
- Send the photo as an inline base64 image, request JSON object mode with thinking disabled for the latency budget, provide the Pydantic-generated schema in the prompt, and validate locally. Use the existing timeout and fallback path for errors, including invalid responses. [Image inputs](https://docs.modelstudio.console.alibabacloud.com/en/model-studio/vision), [structured output](https://docs.modelstudio.console.alibabacloud.com/en/model-studio/qwen-structured-output)

## Alternatives considered

- The native DashScope SDK would add a dependency for a request the existing SDK can send.
- JSON Schema mode on Model Studio Chat Completions falls back to JSON object mode with image inputs. Supplying the schema in the prompt and validating locally gives the application a predictable contract.

## Consequences

Qwen and OpenAI credentials are configured independently. Model Studio reports prompt and completion token counts for evaluation. The cost table uses Singapore International on-demand rates as a baseline and actual account charges may vary by deployment. Recognition accuracy, latency and cost per scan still need a billed benchmark. [Model Studio pricing](https://www.alibabacloud.com/help/en/model-studio/model-pricing)
