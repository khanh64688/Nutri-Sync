# Spec: Jev service (typed decisions)

- **Status:** Implemented (TASK-1.6). The scan pipeline uses both typed decisions (TASK-1.7).
- **Location:** `backend/app/services/jev_service.py`
- **Tests:** `backend/tests/test_jev_service.py` (fake Jev client, no network)
- **Decisions:** [ADR 0005](../adr/0005-jev-first-recognition-pipeline.md),
  [ADR 0018](../adr/0018-implement-jev-service.md)

## Role

First-line recognition. Ask TypeSafe's Jev closed-set questions generated from the
[catalogue](catalogue.md), so every answer is a valid `dish_id`, portion or `topping_id`. Jev
never sees calorie numbers and never returns them.

## About Jev (external facts to re-check on upgrade)

- Typed "decision model": questions built from Choice / Score (and Noul) objects, several
  questions per request, answers returned as validated values with scores.
- Python SDK `typesafe-sdk` — **pin the exact version** (reported breaking changes in minor
  releases); pinned at 0.7.6. Models: only the aliases `jev-latest` and `jev-preview` exist (no
  pinned version), chosen via `JEV_MODEL`; log the `model` each response reports so a silent
  upgrade is visible (ADR 0008).
- Image input is **experimental** and opt-in via request header
  (`TypeSafe-Danger-Zone-Images: true`); TypeSafe states image accuracy is below text.
- Pricing ~$0.042 per 1M input tokens, output free; 32k context. Image latency unpublished.

## Interface

```python
jev_service = JevService()
check: PhotoAndDish = await jev_service.check_photo_and_dish(image_bytes, mime_type)
details: PortionAndToppings = await jev_service.portion_and_toppings(image_bytes, mime_type, dish_id)
```

Reuse the service across calls. Close it with `await jev_service.aclose()` at shutdown.
Both methods take prepared JPEG or PNG bytes.

## Call 1 — photo check + dish (one request)

| Question | Type | Options |
| --- | --- | --- |
| Is this a photo of food? | Noul | probability of yes |
| Is the photo usable (sharp, lit, one dish visible)? | Choice | usable / blurry / dark / multiple dishes |
| Which dish is this? | Choice | every catalogue `dish_id` (labelled with `dish_name` and `description`) + `other` |

`PhotoAndDish` carries `PhotoCheck`, the dish choice and confidence, a confidence flag, and up
to three other catalogue dishes ranked by probability (for the "Sai món" screen).

## Call 2 — portion + toppings (only after a confident dish)

| Question | Type | Options |
| --- | --- | --- |
| Portion size compared with a standard serving of `<dish_name>`? | Choice | small / standard / large |
| For each topping of this dish: is `<topping name>` present? | Noul | probability of yes (one question per topping) |

`PortionAndToppings` carries the portion and its confidence, each topping's probability, and
the IDs of toppings with probability at least `0.5`.

## Rules

- Questions are built at runtime from `nutrition_ref.json`; adding a dish needs no code change.
- Always include the explicit `other` option — never force a catalogue choice.
- Classify the image as food at `0.5` or higher. It is usable when it is food and the
  probability of `usable` meets `JEV_IMAGE_MIN_SCORE`. The dish is confident when it is a
  catalogue option and meets `JEV_DISH_MIN_SCORE`. The scan pipeline uses these flags for routing.
- `JEV_TIMEOUT_SECONDS` limits each request independently and defaults to 20 seconds.
  The SDK makes a single attempt.
  Timeouts, SDK errors, unsupported image input, unknown dish IDs in call 2, and invalid
  answers raise `JevServiceError`.
- If the catalogue grows large (≫ 30 dishes), ask in two levels: `dish_type` first, then the
  dish within it — decide with an ADR when needed.
- Return the latency, reported model, and available token usage for each call. Log scores, latency, and model version
  without sending image data or credentials to logs.

## SDK and evaluation

The benchmark and smoke check share the backend's question builders, client, and answer
parsers. The benchmark reads raw scores for its threshold sweep and keeps its own timeout.

- `AsyncTypeSafeClient(api_key=..., model=JEV_MODEL, timeout=..., retry=RetryPolicy(...))`,
  `system_one(state={"photo": Image(image_bytes)}, questions=..., extra_headers=
  {"TypeSafe-Danger-Zone-Images": "true"})`; questions refer to the image as `` `photo` ``.
- Yes/no questions use `Noul` (answer = probability of yes); choices use `Choice` (answer =
  `choice`, `confidence`, `probabilities`). Dish score = `confidence`; photo-usability score =
  probability of `usable`; alternatives = next 3 catalogue dishes by probability.
- Topping presence: one `Noul` per topping named `topping__<topping_id>`; present if ≥ 0.5.
- Instructions are English; option descriptions use the catalogue's Vietnamese `dish_name` and
  `description`.
- Images must be PNG/JPEG, each side 280–1568 px. The SDK checks the image bytes. The caller
  prepares the file before invoking the service. Uploaded photos use the [image service](image-service.md).

## Tests

Fake client returning scripted answers: question generation matches the catalogue (all dish IDs
+ `other`; correct toppings per dish); answers outside the options are rejected; threshold
handling; timeout and error → `JevServiceError`; alternatives ordered by score.
