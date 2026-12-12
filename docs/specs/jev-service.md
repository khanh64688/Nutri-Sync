# Spec: Jev service (typed decisions)

- **Status:** Service planned (TASK-1.6). Threshold settings are available (ADR 0014).
- **Location:** `backend/app/services/jev_service.py`
- **Tests:** `backend/tests/test_jev_service.py` (fake Jev client, no network)
- **Decision:** [ADR 0005](../adr/0005-jev-first-recognition-pipeline.md)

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

## Interface (planned)

```python
check: PhotoAndDish = await jev_service.check_photo_and_dish(image_bytes, mime_type)
details: PortionAndToppings = await jev_service.portion_and_toppings(image_bytes, mime_type, dish_id)
```

## Call 1 — photo check + dish (one request)

| Question | Type | Options |
| --- | --- | --- |
| Is this a photo of food? | Choice | yes / no |
| Is the photo usable (sharp, lit, one dish visible)? | Choice + Score | usable / blurry / dark / multiple dishes |
| Which dish is this? | Choice + Score | every catalogue `dish_id` (labelled with `dish_name` and `description`) + `other` |

Output: `PhotoCheck` and the dish choice with its score, plus the **top 3 alternative dishes**
by score (for the "Sai món" screen).

## Call 2 — portion + toppings (only after a confident dish)

| Question | Type | Options |
| --- | --- | --- |
| Portion size compared with a standard serving of `<dish_name>`? | Choice + Score | small / standard / large |
| For each topping of this dish: is `<topping name>` present? | Choice + Score | yes / no (one question per topping, 2–5) |

Output: portion and the list of present `topping_id`s.

## Rules

- Questions are built at runtime from `nutrition_ref.json`; adding a dish needs no code change.
- Always include the explicit `other` option — never force a catalogue choice.
- Scores below `JEV_DISH_MIN_SCORE` count as "not sure" (the pipeline hands off to the VLM);
  below `JEV_IMAGE_MIN_SCORE` for usability → retake. Thresholds come from TASK-1.5 data.
- Each call is limited by `JEV_TIMEOUT_SECONDS`; any SDK error or timeout raises
  `JevServiceError` (the pipeline then uses the VLM).
- If the catalogue grows large (≫ 30 dishes), ask in two levels: `dish_type` first, then the
  dish within it — decide with an ADR when needed.
- Log scores and latency per call (no image data, no secrets) for evaluation.

## Prototype in the TASK-1.5 script

The questions above are first built in `evaluation/scripts/jev_questions.py` for the Jev
validation ([ADR 0008](../adr/0008-evaluation-scripts-vlm-check-and-jev-validation.md)), with
what the SDK (`typesafe-sdk` 0.7.6) actually needs:

- `AsyncTypeSafeClient(api_key=..., model=JEV_MODEL, timeout=..., retry=RetryPolicy(...))`,
  `system_one(state={"photo": Image(jpeg_bytes)}, questions=..., extra_headers=
  {"TypeSafe-Danger-Zone-Images": "true"})`; questions refer to the image as `` `photo` ``.
- Yes/no questions use `Noul` (answer = probability of yes); choices use `Choice` (answer =
  `choice`, `confidence`, `probabilities`). Dish score = `confidence`; photo-usability score =
  probability of `usable`; alternatives = next 3 catalogue dishes by probability.
- Topping presence: one `Noul` per topping named `topping__<topping_id>`; present if ≥ 0.5.
- Instructions are English; option descriptions use the catalogue's Vietnamese `dish_name` and
  `description`.
- Images must be PNG/JPEG, each side 280–1568 px (rejected, not resized, otherwise).

TASK-1.6 moves these builders into `jev_service.py` and the script imports them from there.

## Tests

Fake client returning scripted answers: question generation matches the catalogue (all dish IDs
+ `other`; correct toppings per dish); answers outside the options are rejected; threshold
handling; timeout and error → `JevServiceError`; alternatives ordered by score.
