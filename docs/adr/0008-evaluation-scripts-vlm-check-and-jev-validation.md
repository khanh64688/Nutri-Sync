# ADR 0008: Evaluation scripts for the VLM check (TASK-1.4) and Jev validation (TASK-1.5)

- **Status:** Proposed
- **Date:** 2026-12-08
- **Plan:** [docs/plan/0008-evaluation-scripts-vlm-check-and-jev-validation.md](../plan/0008-evaluation-scripts-vlm-check-and-jev-validation.md)
- **Builds on:** [ADR 0005](0005-jev-first-recognition-pipeline.md) (Jev-first),
  [ADR 0007](0007-split-benchmark-tune-and-test.md) (30 `tune` / 30 `test` split)

## Context

TASK-1.4 must show that the configured VLMs answer real photos with valid `VLMMealAnalysis`
JSON, and record latency and cost. TASK-1.5 must measure Jev on food photos, compare Jev-first
with VLM-only, and choose `JEV_DISH_MIN_SCORE` / `JEV_IMAGE_MIN_SCORE`. Both make billed calls,
so they must print a cost estimate and wait for the user's OK.

Facts found while designing (official TypeSafe docs and the `typesafe-sdk` 0.7.6 source):

- SDK: `AsyncTypeSafeClient.system_one(state=..., questions=..., model=..., extra_headers=...)`.
  Questions are `Noul` (yes/no → probability), `Choice` (label, `confidence`, `probabilities`)
  and `Score`. Responses carry `usage.input_tokens` / `output_tokens` and the `model` used.
  `client.models.list()` lists the model names the account can use.
- Images go in `state` as `typesafe_sdk.Image(bytes)` and need the request header
  `TypeSafe-Danger-Zone-Images: true` (400 without it). The SDK does not add it.
- Image limits: PNG/JPEG only; each side 280–1568 px; ≤ 2,458,624 pixels; ≤ 16 MiB. Images
  outside the limits are **rejected, not resized**. 4 of the 60 benchmark images break them
  (one is 480×270, three are larger than 1568 px).
- TypeSafe offers **no pinned model version**: the account's model picker lists only the
  aliases `jev-latest` and `jev-preview` (seen by the user on 2026-12-08). `jev-1.14.0` from
  third-party guides does not exist. Official image examples use `jev-latest`; the SDK's Box
  example uses `jev-preview`. Each response carries `model`, the model that answered.
- `VLMInferenceResult` has no token counts, so cost per scan cannot be measured today.

## Decision

1. **Scripts** in `evaluation/scripts/`, run as modules from the repo root, with `just` recipes:
   - `test_vlm_standalone.py` (TASK-1.4): first 10 `tune` images through the VLM engine as
     configured (or one slot directly with `--slot primary|fallback`); reports parse success
     (must be 100%), latency P50/P95, provider used, fallback count, tokens and cost.
   - `compare_jev_vs_vlm.py` (TASK-1.5): the 30 `tune` images (refuses the `test` set). For each
     image: Jev call 1 (food? usable? which dish/`other`), Jev call 2 (portion + that dish's
     toppings, using Jev's dish), and the VLM engine. Raw answers are saved; Jev-first is then
     **simulated offline** for a grid of dish thresholds, so one paid run covers every threshold.
   - `common.py` (dataset, split, catalogue, image preparation, metrics, cost, confirmation) and
     `jev_questions.py` (questions built from `nutrition_ref.json` + answer parsing + client).
2. **Billing guard:** every script prints the number of calls and an estimated cost, then asks
   for `y` (or `--yes`). `--dry-run` makes no API calls. Raw results are saved so metrics can be
   recomputed with `--recompute` without paying again.
3. **Image preparation** (same bytes to Jev and the VLM, for a fair comparison): images already
   within Jev's limits are sent unchanged; others are resized (aspect kept) and re-encoded as
   JPEG quality 90.
4. **Photo-check extras:** blurred and darkened copies of a few `tune` images are generated on
   the fly (Pillow) and sent to Jev call 1 only, to see whether usability scores separate good
   from bad photos. Real non-food photos can be added later through an optional
   `evaluation/dataset/extras/labels.json`.
5. **Threshold recommendation:** for each dish threshold in 0.00–0.95 (step 0.05) plus "always
   VLM", report dish accuracy, confident-wrong rate, hand-off rate, portion/topping accuracy,
   calorie MAE/MAPE, latency P50/P95 and cost per scan. Recommended = highest dish accuracy;
   ties → lowest threshold (fewest hand-offs). The image threshold is suggested from the gap
   between real benchmark photos and the bad extras. The user makes the final choice; it is
   recorded in ADR 0005.
6. **Token usage in the VLM engine:** add `TokenUsage` (`input_tokens`, `output_tokens`) and
   `VLMInferenceResult.usage`. Providers get `analyze_image_with_usage()`; the base class
   default returns `usage=None`, so existing providers and test doubles keep working.
7. **Configuration and dependency:** `typesafe-sdk==0.7.6` (exact pin); new settings
   `TYPESAFE_API_KEY` and `JEV_MODEL` (default **`jev-latest`**, the stable alias; `jev-preview`
   is the experimental channel). Because no version can be pinned, the script prints the
   account's model list (name, description, release date) before any paid call, stops if
   `JEV_MODEL` is not in it, and saves the list plus the `model` each response reports, so
   results stay tied to the Jev version that produced them. Retries are disabled in the
   evaluation so latency and errors are measured honestly.
8. **Prices** live in `evaluation/model_prices.json` (per `provider:model`, USD per 1M tokens,
   from ADR 0002 / ADR 0005 research), not in code. A missing price gives "cost unknown".
9. **Calorie error** uses the resolver formula from the nutrition-resolver spec inside
   `common.py` until TASK-2.2 provides `nutrition_service.py`; a test checks it reproduces all
   60 `true_calories`.

## Alternatives considered

- **Run Jev-first live per threshold:** pays once per threshold; offline simulation from raw
  answers gives the same numbers for one run.
- **Build `jev_service.py` (TASK-1.6) first and import it:** cleaner reuse, but the user asked
  for 1.4 and 1.5 now; the question builders are written so 1.6 can move them into the service.
- **Send original images to the VLM and resized ones to Jev:** unfair comparison.
- **Download non-food / blurry photos from the web:** untrusted files of unclear licence;
  synthetic blur/dark copies of our own images are free and reproducible.
- **Estimate cost from published token formulas:** none is published for images (Jev, Luna);
  measured `usage` is the only reliable source.

## Consequences

- One `tune` run costs about 30 × (2 Jev + 1 VLM) calls plus 6 Jev extras; the estimate is
  printed before running. The `test` set stays unseen for TASK-4.1.
- The VLM engine change is backward compatible (new optional field).
- **Found gap:** the planned image service (TASK-2.1) outputs WebP, which Jev rejects
  (PNG/JPEG only) and its size rule (long side ≤ 1024 px, no upscaling) can produce images below
  Jev's 280 px minimum. TASK-2.1 needs an ADR to output JPEG (or PNG) within Jev's limits.
- **`jev-latest` can change under us.** A new Jev release can change accuracy and scores, so
  thresholds chosen in TASK-1.5 are valid for the version recorded in the results file. This
  relaxes the earlier "never latest" rule (configuration spec) for now. Open question for
  TASK-1.6: log the reported `model` on every call and re-run TASK-1.5 when it changes, until
  TypeSafe offers pinned versions.
- If `JEV_MODEL` is not in the account's list, the run stops before spending and shows the
  valid names.
