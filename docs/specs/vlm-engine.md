# Spec: VLM engine and prompts

- **Status:** Implemented with GPT-6 Luna primary and Qwen3.8 Flash fallback (ADR 0012).
  TASK-1.4 passed on ten tuning photos from benchmark `2.2.0` (ADR 0015).
- **Location:** `backend/app/services/vlm_engine.py`, `backend/app/core/prompts.py`
- **Tests:** `backend/tests/test_vlm_engine.py`, `backend/tests/test_prompts.py`
- **Decisions:** [ADR 0012](../adr/0012-luna-primary-qwen-fallback.md),
  [Qwen adapter](../adr/0009-qwen-primary-openai-fallback.md),
  [ADR 0003](../adr/0003-per-slot-vlm-configuration.md); role in the pipeline:
  [ADR 0005](../adr/0005-jev-first-recognition-pipeline.md)

## Role

Open-ended recognition for the cases Jev cannot handle: "other" dish, low Jev score, Jev
failure, or the user rejecting Jev's dish and alternatives. Returns a `VLMMealAnalysis`; never
calories.

## Interface

```python
result: VLMInferenceResult = await vlm_engine.analyze_meal_image(
    image_bytes, mime_type="image/jpeg", context_notes=None)
# VLMInferenceResult: analysis (VLMMealAnalysis), provider_used ("openai:gpt-6-luna"),
#                     latency_ms (total), is_fallback (bool),
#                     usage (TokenUsage | None: input_tokens, output_tokens of the call that answered)
```

`usage` is used to measure cost per scan ([ADR 0008](../adr/0008-evaluation-scripts-vlm-check-and-jev-validation.md)).
It covers only the provider that answered; a primary call that timed out may still be billed and
is not counted.

`vlm_engine` is a module-level singleton built from configuration at import.

## Providers

`BaseVLMProvider` (abstract): `model_name`, `api_key`, `provider_id` (`"<provider>:<model>"`),
`analyze_image(image_bytes, mime_type, context_notes) -> VLMMealAnalysis`, and
`analyze_image_with_usage(...) -> (VLMMealAnalysis, TokenUsage | None)` — the base default calls
`analyze_image` and returns `None` usage; Qwen and OpenAI read `usage.prompt_tokens` /
`completion_tokens`, Gemini reads `usage_metadata.prompt_token_count` and
`candidates_token_count + thoughts_token_count`. The engine calls `analyze_image_with_usage`.

| Provider | SDK / call | Request details |
| --- | --- | --- |
| `QwenProvider` | `openai` — `AsyncOpenAI().chat.completions.create` against Model Studio | System and user prompts, inline base64 image, JSON object mode, and `enable_thinking=false`. The prompt includes the schema generated from `VLMMealAnalysis`. The adapter validates the JSON locally; empty or invalid output triggers the engine's failure path. |
| `OpenAIProvider` | `openai` — `AsyncOpenAI().chat.completions.parse(response_format=VLMMealAnalysis)` | System prompt + user prompt + image as base64 data URI (`detail: "high"`). **No `temperature`** (reasoning models reject it). `reasoning_effort` only if `OPENAI_REASONING_EFFORT` is set. |
| `GeminiProvider` | `google-genai` — `client.aio.models.generate_content` | `system_instruction`, `response_mime_type="application/json"`, `response_schema=VLMMealAnalysis`, `temperature=0.2`; image inline. |

The provider registry supports `qwen`, `openai` and `gemini`. Add a provider through a subclass
and a registry entry. `build_provider()` / `build_default_providers()` create the slots from
`VLM_PRIMARY_*` / `VLM_FALLBACK_*` and validate them
(see [configuration](configuration.md)).

## Behaviour

1. Call the primary (default GPT-6 Luna) with `asyncio.wait_for(..., VLM_PRIMARY_TIMEOUT_SECONDS)`.
2. On success → result with `is_fallback=False`.
3. On timeout or any exception: if fallback disabled → `VLMEngineError("...fallback is
   disabled...")`; if the fallback has no API key → `VLMEngineError`.
4. Call the fallback (default Qwen3.8 Flash) with its own `VLM_FALLBACK_TIMEOUT_SECONDS` timer.
5. On success → `is_fallback=True`, `latency_ms` = total since step 1.
6. Both fail → `VLMEngineError("All VLM providers failed. Primary: … | Fallback: …")`; a
   fallback timeout reads "fallback timed out after N s".

The model calls have a combined timeout budget of 40 s (20 s per slot by default).
See [ADR 0028](../adr/0028-set-scan-model-timeouts-to-20-seconds.md).
Provider failures are logged by exception type. The benchmark saves status and stage timing.

## Prompts (`prompts.py`)

- **System prompt** (Vietnamese): role, the list of 30 catalogue dishes with `dish_id`s, rules
  for look-alike dishes (e.g. phở bò tái vs chín, cơm tấm sườn vs sườn bì chả), hidden-calorie
  items to report in `modifiers_detected`, and an instruction to invent a snake_case `dish_id`
  for dishes outside the list.
- **User prompt**: asks for `VLMMealAnalysis` JSON; appends `context_notes` when given (used to
  tell the VLM which dish the user rejected).
- **Few-shot examples** (`FEW_SHOT_EXAMPLES`, 3 dishes) and `get_few_shot_prompt_text()`.

## Known gaps

- **Few-shot examples are not sent.** The providers use only `get_system_prompt()` and
  `get_user_prompt()`; `get_few_shot_prompt_text()` is used only by tests. Decide whether to
  include it (cost: more input tokens) — needs an ADR.
- **The dish list in the system prompt is hand-written**, so adding a catalogue dish also needs a
  prompt edit. Generating it from `nutrition_ref.json` would make the catalogue the single
  source — needs an ADR.
- **`modifiers_detected` is free text**; values are not checked against the dish's
  `topping_id`s. The planned `RecognitionResult` conversion filters them
  ([data-contract](data-contract.md#planned-changes-jev-first-adr-0005)).

## Tests

Offline with mock providers: primary success, primary timeout → fallback, primary error →
fallback, both fail, fallback disabled, fallback timeout, slot selection/validation, OpenAI
and Qwen request shape, and Qwen output validation and token usage. One `live` test (Gemini,
billed) is excluded from `just test`.
