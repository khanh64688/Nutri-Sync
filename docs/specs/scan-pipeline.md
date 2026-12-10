# Spec: Scan pipeline (orchestrator)

- **Status:** Planned (TASK-1.7)
- **Location:** `backend/app/services/scan_pipeline.py`
- **Tests:** `backend/tests/test_scan_pipeline.py` (fake Jev and VLM)
- **Decision:** [ADR 0005](../adr/0005-jev-first-recognition-pipeline.md)

## Role

Decide, for one scan, which recognizer answers and what the user sees. Produces a
`RecognitionResult` (see [data-contract](data-contract.md#planned-changes-jev-first-adr-0005))
or a retake request; the [nutrition resolver](nutrition-resolver.md) turns a supported result
into calories.

## Interface (planned)

```python
outcome = await scan_pipeline.scan(image_bytes, mime_type, force_use_photo=False)
outcome = await scan_pipeline.rescan_after_reject(image_bytes, mime_type, rejected_dish_id)
```

## Routing rules

| # | Situation | Action | `source` |
| --- | --- | --- | --- |
| 1 | `JEV_ENABLED=false` | VLM engine only | `vlm` |
| 2 | Jev call 1: not food, or usability score < `JEV_IMAGE_MIN_SCORE`, and not `force_use_photo` | Return `needs_retake` with the issue; **no VLM call** | — |
| 3 | Jev call 1: dish = `other`, or dish score < `JEV_DISH_MIN_SCORE` | VLM engine | `vlm` |
| 4 | Jev error or timeout (either call) | VLM engine | `vlm` |
| 5 | Confident dish | Jev call 2 → portion + toppings | `jev` |
| 6 | VLM returns a `dish_id` in the catalogue | Use it; keep only valid `topping_id`s from `modifiers_detected`; portion from `detected_portion` | `vlm` |
| 7 | VLM returns a dish **not** in the catalogue | `unsupported_dish_name` = VLM `dish_name`; **no calories**; log the name | `vlm` |
| 8 | VLM engine fails (`VLMEngineError`) | Raise `ScanPipelineError` (API returns a friendly 5xx) | — |

`force_use_photo=True` ("Dùng ảnh này") skips rule 2 and continues with the dish answer.

## "Sai món" (wrong dish)

1. The client first shows Jev's top 2–3 alternatives from the original scan (no server call).
   Picking one goes straight to confirmation with that `dish_id` (portion/toppings re-asked via
   Jev call 2, or left for the user to set).
2. If none fits: `rescan_after_reject` calls the VLM engine with
   `context_notes = "Người dùng xác nhận đây KHÔNG phải món <dish_name> (<dish_id>)."` using the
   image stored in the scan session (no re-upload). Rules 6–8 apply; a VLM answer equal to the
   rejected `dish_id` is treated as "not sure" and returned with a note.

## Outputs and telemetry

Every outcome records: `source`, Jev scores, whether the VLM was used and why (rule number),
latency per stage, `provider_used` for VLM calls. These feed TASK-1.5 / 4.2 metrics
(hand-off rate, confident-wrong rate, cost per scan).

## Latency budget

Jev call 1 + Jev call 2 on the common path; VLM adds up to 3.5s (primary) or 7.5s (fallback).
The PRD target (P50 ≤ 2.5s) is met only if the Jev path is fast and the hand-off rate is low —
both measured in TASK-1.5.

## Tests

One test per routing rule above, plus: `force_use_photo`, reject flow with `context_notes`
content, VLM repeating the rejected dish, telemetry fields present.
