# Spec: Benchmark and evaluation

- **Status:** Implemented (TASK-0.2, TASK-1.4–1.5, TASK-4.1–4.3). TASK-1.4 and TASK-1.5 are complete on benchmark `2.2.0`. The VLM check parsed
  and correctly classified 10 of 10 photos. The Jev sweep set the initial thresholds.
  [ADR 0015](../adr/0015-record-phase-one-evaluation-results.md) records the tuning results.
  Benchmark `2.3.0` revises five portion labels. The [course report](../report/README.md)
  rescores the saved tuning predictions against those labels. The TASK-4.1 runner is implemented.
  It reports an angle-balanced portion score and can run the six-photo balanced subset on demand
  with optional VLM deadlines for timeout diagnostics.
  Saved full and balanced held-out runs on benchmark `2.3.0` are available. TASK-4.2–4.3 are complete
  with offline metrics, five charts and the [experimental report](../EXPERIMENTAL_RESULTS.md)
  ([ADR 0047](../adr/0047-complete-held-out-metrics-and-research-report.md)). Physical-device and
  independently measured meal evaluation remain follow-up research.
- **Location:** `evaluation/dataset/` (implemented), `evaluation/scripts/`,
  `evaluation/results/`, `evaluation/charts/`
- **Tests:** `backend/tests/test_ground_truth.py`, `backend/tests/test_evaluation.py` (scripts,
  offline), `backend/tests/test_report_charts.py` (offline report scoring and export)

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

Version `2.2.0` replaces seven photos in `tune` and seven in `test`. Version `2.3.0` assigns
`small` to `SMP-019`, `SMP-020`, `SMP-029`, `SMP-030`, and `SMP-031` and recomputes their
reference nutrition from the catalogue. See [ADR 0019](../adr/0019-relabel-small-benchmark-portions.md).

Distribution in `2.3.0`: portion small 5 / standard 27 / large 28, angle 45° 30 / 90° 30,
and dish type dry 30 / soup 24 / snack 6.

### Limitation (important for the report)

`true_calories` and `true_macronutrients` equal the catalogue formula exactly for all 60
samples (see [nutrition-resolver](nutrition-resolver.md#formula)). The labels were not
obtained by weighing food. Therefore **calorie MAE/MAPE on this set measures recognition
errors only** (wrong dish, portion or toppings) — not how far the catalogue is from real food.
The report must say so. Only five labels are `small`, with two on `tune` and three on `test`.
An angle-only baseline (45° → standard, 90° → large) matches 53/60 revised portion labels,
versus 58/60 in `2.2.0`. Use the revised labels as benchmark references and report the
residual association when interpreting portion and nutrition metrics.

## Splits: tune vs test (implemented, [ADR 0007](../adr/0007-split-benchmark-tune-and-test.md))

`evaluation/dataset/splits.json` divides the 60 samples into two disjoint sets of 30, one
image per dish in each:

| Set | Used by | Purpose |
| --- | --- | --- |
| `tune` | TASK-1.5 | Jev validation; `JEV_DISH_MIN_SCORE` / `JEV_IMAGE_MIN_SCORE` are chosen here |
| `test` | TASK-4.1 (→ 4.2, 4.3) | Final Jev-first vs VLM-only numbers; never used for tuning |

The original assignment alternated standard and large benchmark portions in `tune` across dish
pairs. The split is fixed by sample ID. View-angle labels describe the photos and are annotated
separately from portion. Each set has 15 images per view angle. In `2.3.0`, `tune` has 2 small,
14 standard, and 14 large portions. `test` has 3 small, 13 standard, and 14 large portions.
`just test` checks split membership, dish coverage, and view-angle balance.

Sample size: with 30 images one error moves an accuracy by 3.3 points (top-1 ≥ 80% means
≥ 24/30). Per-dish accuracy cannot be measured (one image per dish per set); report overall and
per dish type, and state the sample size.

### Angle-balanced portion evaluation

| Split | Angle | Small | Standard | Large |
| --- | --- | ---: | ---: | ---: |
| `tune` | 45° | 1 | 14 | 0 |
| `tune` | 90° | 1 | 0 | 14 |
| `test` | 45° | 2 | 12 | 1 |
| `test` | 90° | 1 | 1 | 13 |

TASK-4.1 gives each of the six `test` cells one-sixth of the balanced portion score and uses
every image within each cell. In the JSON, `portion_by_angle_and_label` contains the sample
count, correct count, and accuracy per cell. `portion_accuracy_angle_portion_balanced` is
their mean accuracy. A missing cell makes that score unavailable. Retakes, failures, and
unsupported dishes remain in the denominator of their respective cells, as they do for the
unweighted portion accuracy. Both scores use exact portion-label agreement.

The angle-only rule 45° → standard, 90° → large matches 25/30 raw held-out labels and two of
six cells after balancing (33.3%). Three held-out cells contain only one photo each, so the
balanced result is a diagnostic. It uses assigned benchmark labels and needs independent
serving measurements for validation. This view uses the same 30 held-out photos and adds no
model calls. See [ADR 0023](../adr/0023-balance-portion-evaluation-by-angle.md).

### Materialized balanced subset

[`ground_truth_angle_portion_balanced.json`](../../evaluation/dataset/subsets/ground_truth_angle_portion_balanced.json)
contains one complete ground-truth record for each angle and portion cell. In benchmark 2.3.0,
the smallest cell in `test` has one record, so six is the largest equally populated subset.
Within each cell, take the first sample in `test` order. This selection uses only metadata.
Each selected record, including all labels, nutrition fields, and provenance, matches its source
record exactly. Image paths point to the existing photos, relative to the repository root.

Use the file for small balanced checks on the existing benchmark labels. All six records are
members of `test`. Run the subset on demand with `--balanced-subset`. The default fixed-policy
comparison uses the complete held-out set and reports the weighted score defined above.
See [ADR 0024](../adr/0024-materialize-balanced-portion-subset.md) and
[ADR 0025](../adr/0025-run-the-balanced-benchmark-subset.md).

## Scripts

Scripts read `splits.json` and run only on their own set. Design: [ADR 0008](../adr/0008-evaluation-scripts-vlm-check-and-jev-validation.md).

| Script | Task | Billed | Status | Purpose |
| --- | --- | :---: | --- | --- |
| `evaluation/scripts/test_vlm_standalone.py` | 1.4 | ✅ | Complete on benchmark `2.2.0` | First 10 `tune` images through the VLM engine or one slot: parse success, latency, provider, tokens, cost |
| `evaluation/scripts/compare_jev_vs_vlm.py` | 1.5 | ✅ | Complete on benchmark `2.2.0` | `tune` set, 30 images (+ blurry/dark extras): Jev-first vs VLM-only; suggests Jev thresholds |
| `evaluation/scripts/run_benchmark.py` | 4.1 | ✅ | Implemented | `test` set, 30 images: paired scan-pipeline results in `evaluation/results_benchmark.json` |
| `evaluation/scripts/generate_report_charts.py` | 4.2 | — | Implemented | Metrics tables and charts from saved results |

`evaluation/scripts/common.py` handles datasets, splits, image preparation, metrics, costs, and
confirmation. The Jev scripts use the backend [Jev adapter](jev-service.md) for question
building, SDK calls, and response parsing. Prices: `evaluation/model_prices.json` (USD per 1M
tokens per `provider:model`; update when prices change). The Qwen3.8 Flash estimate uses the
Singapore International on-demand rate and can differ by deployment. Results: `evaluation/results/`.

All billed scripts need the user's OK before running: they print the number of calls and an
estimated cost, then ask for `y` (or take `--yes`). `--dry-run` checks images, questions and
configuration without any API call. Raw per-sample results are saved after every image, so
metrics can be recomputed with `--recompute <results.json>` without new API calls.
This command uses the reference fields embedded in its input. To rescore against a label-only
revision, join the current `true_portion` and `true_calories` by sample ID in a copy first.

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
| `just eval-benchmark --dry-run` | Prepare all 30 test images, print angle/portion counts, thresholds, estimated calls, and cost |
| `just eval-benchmark` | Ask for approval, then run the fixed-policy comparison on `test` |
| `just eval-benchmark --balanced-subset --dry-run` | Validate and prepare the six balanced test images without API calls |
| `just eval-benchmark --balanced-subset` | Ask for approval, then run both modes on the six-photo diagnostic subset |
| `just eval-benchmark --balanced-subset --vlm-primary-timeout 30 --vlm-fallback-timeout 60 --out evaluation/results_benchmark_balanced_longer_timeouts.json` | Ask for approval, then run both modes with longer VLM deadlines and save a fresh result |
| `just report-charts` | Recompute both saved runs offline and export metrics and charts |

### TASK-4.1 comparison

Both modes process the same prepared bytes per test sample. Jev-first uses the configured
cutoffs (defaults 0.70 for dish confidence and 0.05 for image usability). A retake ends the
first attempt. The VLM-only pipeline disables Jev for that instance. The CLI records the
effective configuration, benchmark version, catalogue-based reference, predictions, route,
stage latency, and token usage. It checkpoints after each mode finishes a scan and marks the
run complete after the final paired summary. Use `--out` to choose a fresh results path.

The runner records `selection` as `full_test` or `balanced_subset` and uses `split: test` for
both. The balanced selection validates the source version, exact test records, and one image
per angle/portion cell before calling a provider. It saves by default to
`evaluation/results_benchmark_balanced.json`. The full test default is
`evaluation/results_benchmark.json`. Both use the same thresholds and scoring policy.

Dish and portion accuracy use all test photos, including retakes, unsupported dishes, and
provider failures. Calorie error uses the shared catalogue arithmetic and reports coverage.
The summary records retakes, VLM usage, Jev hand-offs, failures, P50/P95, and cost coverage.
The mean cost requires complete usage for all attempted stages. Timing covers the recognition
service and reports image preparation separately. HTTP, persistence, and user interaction
belong to the later application evaluation.

Common options: `--limit N` (first N images), `--out PATH`, `--yes`, `-v` (info logs).

The held-out comparison defaults to 20 s per Jev request and 20 s per VLM slot
(GPT-6 Luna primary and Qwen3.8 Flash fallback). See
[ADR 0028](../adr/0028-set-scan-model-timeouts-to-20-seconds.md).
The runner prints the effective provider deadlines during the dry run and before the billing
prompt. For a diagnostic run, `--vlm-primary-timeout SECONDS` and `--vlm-fallback-timeout SECONDS`
override their slots independently for both benchmark modes. Each override must be finite and
greater than zero. The saved `config` contains the actual deadlines. Longer deadlines change
the conditions for accuracy and latency comparisons. See
[ADR 0012](../adr/0012-luna-primary-qwen-fallback.md) and
[ADR 0027](../adr/0027-override-benchmark-vlm-timeouts.md).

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

Calorie error uses the [nutrition resolver](nutrition-resolver.md) through `common.py`.
Predicted toppings are filtered to the predicted dish's `topping_id`s. A predicted dish outside
the catalogue counts as "no estimate".

## Metrics

| Metric | Definition |
| --- | --- |
| Dish top-1 accuracy | predicted `dish_id` == `true_dish_id` |
| Portion accuracy | predicted portion == `true_portion` |
| Portion precision / recall | per label, missing predictions are false negatives for the true label |
| Topping precision / recall | micro-aggregate intersections and differences of topping ID sets per sample; missing predictions contribute reference toppings as false negatives |
| Calorie MAE / MAPE | via the resolver; split dry vs soup (PRD: MAPE ≤ 15% dry, ≤ 25% soup) |
| Confident-wrong rate | wrong dish accepted directly by Jev, divided by all scans; also report the denominator among accepted Jev scans |
| Hand-off rate | share of scans that used the VLM |
| Retake rate | share flagged unusable (should be ~0 on this set) |
| Latency P50 / P95 | end-to-end and per stage |
| Cost per scan | from token usage × configured prices |

Acceptance targets (PRD): top-1 ≥ 80%, MAPE as above, P50 ≤ 3.0s (system) / ≤ 2.5s (target),
no crashes from malformed model output.

### TASK-4.2 offline report generation

`just report-charts` validates both complete TASK-4.1 artifacts against the current benchmark
version, exact split/subset membership and embedded labels, then recomputes their summaries
using the runner's shared scoring and backend nutrition resolver. Inputs are read-only. Use
`--full`, `--balanced`, `--out-dir` and `--report-assets` to select alternate inputs and output
directories. It never calls a recognition provider.

`evaluation/charts/metrics.json` stores both runs independently with their original
configuration, sample counts, summaries, per-type nutrition error and coverage, per-label
portion precision/recall, topping TP/FP/FN, route and stage breakdown, paired coverage/errors,
accepted-Jev wrong cases, and per-sample signed calorie errors. Percentages use their stated
denominators. Missing estimates are excluded from calorie errors and included in recognition
accuracy. Known cost divided by all scans is a lower bound when any scan has missing usage;
full means are null in that case. Provider-level JSON failure rates cannot be reconstructed
from the saved telemetry. Report latency is recognition-service latency, with image preparation
and recorded stage latencies separately.

Matplotlib exports PNG figures for the primary full test run into `evaluation/charts/` and
matching vector PDF figures into `docs/report/assets/charts/` for the LaTeX report. Show
recognition metrics, per-label portion confusion, calorie MAE/MAPE by reference dish type,
latency/routing/cost, and signed errors and first-failed-stage counts. Both runs are analyzed
in the numerical output, but the six-photo diagnostic is never pooled with the full test run.

## Report (TASK-4.3)

`docs/EXPERIMENTAL_RESULTS.md`: Jev-first vs VLM-only comparison, failure-case analysis
(hidden calories, soup dishes, confident-wrong Jev answers) and the dataset limitation above.

The [UET–VNU course report](../report/README.md) documents the recorded TASK-1.4 and TASK-1.5
tuning runs, the saved 30-photo TASK-4.1 comparison, the six-photo diagnostic, and the Phase 2–4
offline verification. Its results chapter reports each run with its own configuration and denominator.
The separate TASK-4.3 deliverable uses the generated metrics and links to the figures. The root
README provides startup, scanning, meal confirmation, journal and reproduction guidance.

The course report illustrates the joint angle and portion distribution with attributed benchmark
photos and groups each saved tuning outcome by its first failed stage. Group in this order:
no response, predicted dish outside the catalogue, wrong supported dish, and then (for correct
dishes) wrong portion, wrong topping set, both, or full match. Use revised benchmark `2.3.0`
labels, Jev-first at the selected dish cutoff, and the VLM-only baseline. Discuss observable
evidence, possible causes, and follow-up checks separately from the category counts.
