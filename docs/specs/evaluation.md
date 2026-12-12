# Spec: Benchmark and evaluation

- **Status:** TASK-1.4 and TASK-1.5 are complete on benchmark `2.2.0`. The VLM check parsed
  and correctly classified 10 of 10 photos. The Jev sweep set the initial thresholds.
  [ADR 0015](../adr/0015-record-phase-one-evaluation-results.md) records the tuning results.
  TASK-4.1–4.3 are planned.
- **Location:** `evaluation/dataset/` (implemented), `evaluation/scripts/`,
  `evaluation/results/`, `evaluation/charts/` (planned)
- **Tests:** `backend/tests/test_ground_truth.py`, `backend/tests/test_evaluation.py` (scripts,
  offline)

## Dataset (implemented)

`evaluation/dataset/ground_truth.json` + `evaluation/dataset/images/` (60 images, 30 dishes ×
2). Each sample records its source. The sources include 30VNFoods (IEEE 2021), researcher-curated
photos, and attributed or user-supplied photos added during the label audit.

Per sample: `sample_id`, `image_name`, `image_path`, `true_dish_id`, `true_dish_name`,
`dish_type`, `view_angle`, `true_portion`, `portion_multiplier`, `true_toppings`,
`true_calories`, `true_macronutrients` (P/C/F), `provenance`.

For a replacement photo, keep its sample ID, dish ID, and split. Record the source, creator,
license, and any image edits in `provenance`. Review the new image against the catalogue dish and
recompute the nutrition reference for its assigned benchmark portion and supported toppings.

Version `2.2.0` replaces seven photos in `tune` and seven in `test`.

Distribution: portion standard 30 / large 30 (no `small`); angle 45° 30 / 90° 30; dish type
dry 30 / soup 24 / snack 6.

### Limitation (important for the report)

`true_calories` and `true_macronutrients` equal the catalogue formula exactly for all 60
samples (see [nutrition-resolver](nutrition-resolver.md#formula)). The labels were not
obtained by weighing food. Therefore **calorie MAE/MAPE on this set measures recognition
errors only** (wrong dish, portion or toppings) — not how far the catalogue is from real food.
The report must say so. Also: no `small` portions are present, so small-portion accuracy is
untested.

## Splits: tune vs test (implemented, [ADR 0007](../adr/0007-split-benchmark-tune-and-test.md))

`evaluation/dataset/splits.json` divides the 60 samples into two disjoint sets of 30, one
image per dish in each:

| Set | Used by | Purpose |
| --- | --- | --- |
| `tune` | TASK-1.5 | Jev validation; `JEV_DISH_MIN_SCORE` / `JEV_IMAGE_MIN_SCORE` are chosen here |
| `test` | TASK-4.1 (→ 4.2, 4.3) | Final Jev-first vs VLM-only numbers; never used for tuning |

The original assignment alternated standard and large benchmark portions in `tune` across dish
pairs. The split is fixed by sample ID. View-angle labels describe the photos and are independent
of the assigned portions. For version `2.2.0`, `SMP-018` is oblique and `SMP-039` is overhead.
Each set has 15 images per view angle and 15 per portion. `just test` checks split membership,
dish coverage, and view-angle balance.

Sample size: with 30 images one error moves an accuracy by 3.3 points (top-1 ≥ 80% means
≥ 24/30). Per-dish accuracy cannot be measured (one image per dish per set); report overall and
per dish type, and state the sample size.

## Scripts

Scripts read `splits.json` and run only on their own set. Design: [ADR 0008](../adr/0008-evaluation-scripts-vlm-check-and-jev-validation.md).

| Script | Task | Billed | Status | Purpose |
| --- | --- | :---: | --- | --- |
| `evaluation/scripts/test_vlm_standalone.py` | 1.4 | ✅ | Complete on benchmark `2.2.0` | First 10 `tune` images through the VLM engine or one slot: parse success, latency, provider, tokens, cost |
| `evaluation/scripts/compare_jev_vs_vlm.py` | 1.5 | ✅ | Complete on benchmark `2.2.0` | `tune` set, 30 images (+ blurry/dark extras): Jev-first vs VLM-only; suggests Jev thresholds |
| `evaluation/scripts/run_benchmark.py` | 4.1 | ✅ | Planned | `test` set, 30 images: full pipeline (both modes via `JEV_ENABLED`), per-sample results to `evaluation/results_benchmark.json` |
| `evaluation/scripts/generate_report_charts.py` | 4.2 | — | Planned | Metrics tables and charts from saved results |

Shared code: `evaluation/scripts/common.py` (dataset, split, catalogue, image preparation,
metrics, cost, confirmation) and `evaluation/scripts/jev_questions.py` (Jev questions built from
the catalogue, answer parsing, client). Prices: `evaluation/model_prices.json` (USD per 1M
tokens per `provider:model`; update when prices change). The Qwen3.8 Flash estimate uses the
Singapore International on-demand rate and can differ by deployment. Results: `evaluation/results/`.

All billed scripts need the user's OK before running: they print the number of calls and an
estimated cost, then ask for `y` (or take `--yes`). `--dry-run` checks images, questions and
configuration without any API call. Raw per-sample results are saved after every image, so
metrics can be recomputed with `--recompute <results.json>` without new API calls.

### How to run

| Command | What it does |
| --- | --- |
| `just check-jev` | After confirmation, send the first `tune` photo to the configured Jev model in one request and print its predicted dish, expected dish, and latency. The check skips retries and calls no VLM. |
| `just check-jev --dry-run` | Prepare the first `tune` photo and show the configured Jev model without calling the API |
| `just eval-vlm --dry-run` | TASK-1.4 plan and cost estimate, no calls |
| `just eval-vlm` | TASK-1.4: 10 images through the engine as configured (billed) |
| `just eval-vlm --slot primary` / `--slot fallback` | Call one slot directly (60 s timeout) to check its model ID and raw latency |
| `just eval-jev --dry-run` | TASK-1.5 plan, cost estimate and a preview of the Jev questions, no calls |
| `just eval-jev` | TASK-1.5: 30 `tune` images + 6 extras (billed) |
| `just eval-jev --recompute evaluation/results/jev_vs_vlm.json` | Recompute tables from saved results, no calls |

Common options: `--limit N` (first N images), `--out PATH`, `--yes`, `-v` (info logs).

Engine mode defaults to GPT-6 Luna (10 s) with Qwen3.8 Flash as fallback (12 s).
See [ADR 0012](../adr/0012-luna-primary-qwen-fallback.md) for the tuning results.

### Image preparation

The same bytes go to Jev and the VLM. Images within Jev's limits (PNG/JPEG, each side
280–1568 px, ≤ 2,458,624 pixels) are sent unchanged; others are resized with the aspect ratio
kept and re-encoded as JPEG quality 90. In the benchmark this affects 4 images.

### TASK-1.4 output (`evaluation/results/vlm_standalone[_<slot>].json`)

Per image: `sample_id`, `ok`, `error`, `provider_used`, `is_fallback`, `latency_ms`, `usage`,
`cost_usd`, predicted vs true dish. Summary: parse success rate (**must be 100%**; the script
exits with code 1 otherwise), latency P50/P95/max, fallback count, providers seen, dish accuracy
(informational), mean cost per scan.

### TASK-1.5 method (`evaluation/results/jev_vs_vlm.json`)

Before any paid call the script prints the account's Jev models (only aliases exist:
`jev-latest`, `jev-preview`), stops if `JEV_MODEL` is not among them, and saves the list in the
results `config`. Every Jev answer stores the `model` the API reports; the summary's
`models_seen` shows which Jev version(s) answered (more than one = Jev changed mid-run).

For each `tune` image (sequential calls, Jev retries disabled, Jev timeout 20 s):

1. **Jev call 1:** `is_food` (yes/no probability), `photo_quality` (`usable` / `blurry` /
   `dark` / `multiple_dishes`), `dish` (every catalogue `dish_id` + `other`).
2. **Jev call 2** (if food and dish ≠ `other`): `portion` (small/standard/large) and one yes/no
   per topping of **Jev's** dish.
3. **VLM engine** with the configured slot timeouts.

Extras: 3 blurred + 3 darkened copies of `tune` images (generated, not saved), plus any images
listed in the optional `evaluation/dataset/extras/labels.json`
(`[{"image_name": ..., "expected": "not_food" | "blurry" | "dark" | "multiple_dishes"}]`).
They get Jev call 1 only.

Jev-first is then **simulated** from the saved answers for each dish threshold `t` (0.00–0.95,
step 0.05), next to a VLM-only baseline: Jev error, dish `other`, or dish confidence < `t` →
the VLM's answer (hand-off; latency = Jev call 1 + VLM); otherwise Jev's dish, portion and
toppings (latency = call 1 + call 2). A call-2 error also hands off. The retake rule is
reported separately (image threshold) and not applied in the dish sweep — as if the user
tapped "Dùng ảnh này", so call 2 runs whenever the dish is not `other`.

The report also shows Jev on its own: top-1 and top-3 dish accuracy (top-3 = dish + first two
alternatives, what the "Sai món" screen offers), `other` answers, not-food flags, errors, and
latency per call.

Suggested values:

- `JEV_DISH_MIN_SCORE`: the threshold with the highest dish accuracy; ties → the lowest
  threshold (fewest hand-offs).
- `JEV_IMAGE_MIN_SCORE`: the `usable` probability that best separates real `tune` photos
  (should pass) from bad extras (should be flagged); reported with the false-retake rate.

[ADR 0014](../adr/0014-save-jev-threshold-defaults.md) records the selected defaults of `0.70`
and `0.05`. Evaluation mode continues to sweep its full ranges.

Calorie error uses the resolver formula ([nutrition-resolver](nutrition-resolver.md#formula))
implemented in `common.py` until TASK-2.2; predicted toppings are filtered to the predicted
dish's `topping_id`s. A predicted dish not in the catalogue counts as "no estimate".

## Metrics

| Metric | Definition |
| --- | --- |
| Dish top-1 accuracy | predicted `dish_id` == `true_dish_id` |
| Portion accuracy | predicted portion == `true_portion` |
| Topping precision / recall | per sample, over `true_toppings` |
| Calorie MAE / MAPE | via the resolver; split dry vs soup (PRD: MAPE ≤ 15% dry, ≤ 25% soup) |
| Confident-wrong rate | wrong dish with Jev score ≥ `JEV_DISH_MIN_SCORE` (silent errors) |
| Hand-off rate | share of scans that used the VLM |
| Retake rate | share flagged unusable (should be ~0 on this set) |
| Latency P50 / P95 | end-to-end and per stage |
| Cost per scan | from token usage × configured prices |

Acceptance targets (PRD): top-1 ≥ 80%, MAPE as above, P50 ≤ 3.0s (system) / ≤ 2.5s (target),
no crashes from malformed model output.

## Report (TASK-4.3)

`docs/EXPERIMENTAL_RESULTS.md`: Jev-first vs VLM-only comparison, failure-case analysis
(hidden calories, soup dishes, confident-wrong Jev answers) and the dataset limitation above.
