"""TASK-4.1: run both recognition modes on the held-out test split."""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from backend.app.core.config import ROOT_DIR, settings
from backend.app.data.catalogue import load_catalogue
from backend.app.models.schemas import RecognitionResult, ScanTelemetry
from backend.app.services.scan_pipeline import ScanPipeline, ScanPipelineError
from backend.app.services.vlm_engine import VLMEngine, vlm_engine
from evaluation.scripts import common as c

DEFAULT_OUT = ROOT_DIR / "evaluation" / "results_benchmark.json"
BALANCED_OUT = ROOT_DIR / "evaluation" / "results_benchmark_balanced.json"
BALANCED_DATASET = c.DATASET_DIR / "subsets" / "ground_truth_angle_portion_balanced.json"
Mode = Literal["jev_first", "vlm_only"]
MODES: tuple[Mode, Mode] = ("jev_first", "vlm_only")
ANGLES = ("45_degree", "90_degree")


class BenchmarkAttempt(BaseModel):
    status: Literal["recognized", "unsupported", "needs_retake", "uncertain", "failed"]
    recognition: RecognitionResult | None = None
    telemetry: ScanTelemetry
    cost_usd: float | None = None
    known_cost_usd: float


class BenchmarkSample(BaseModel):
    sample_id: str
    image_name: str
    true_dish_id: str
    true_portion: Literal["small", "standard", "large"]
    true_toppings: list[str]
    true_calories: int
    dish_type: str
    view_angle: Literal["45_degree", "90_degree"]
    image_preparation_ms: float
    image_resized: bool
    mode_order: tuple[Mode, Mode]
    outcomes: dict[Mode, BenchmarkAttempt] = Field(default_factory=dict)


def _usage_cost(telemetry: ScanTelemetry, prices: dict) -> tuple[float | None, float]:
    costs = []
    for stage in telemetry.stages:
        model_key = stage.model if stage.name == "vlm" else f"typesafe:{settings.JEV_MODEL}"
        usage = stage.usage
        price = prices.get(model_key) if model_key else None
        if not stage.ok or usage is None or price is None:
            costs.append(None)
        elif price["output_per_1m"] > 0 and usage.output_tokens is None:
            costs.append(None)
        else:
            costs.append(c.cost_usd(model_key, usage.input_tokens, usage.output_tokens, prices))
    # Missing usage for a failed primary is possible even if the fallback reports its own.
    complete_cost = None if telemetry.vlm_fallback else c.sum_known(costs)
    return complete_cost, sum(cost for cost in costs if cost is not None)


async def _attempt(pipeline: ScanPipeline, image: c.PreparedImage, prices: dict) -> BenchmarkAttempt:
    try:
        outcome = await pipeline.scan(image.data, image.mime_type)
    except ScanPipelineError as exc:
        cost, known = _usage_cost(exc.telemetry, prices)
        return BenchmarkAttempt(
            status="failed", telemetry=exc.telemetry, cost_usd=cost, known_cost_usd=known,
        )
    cost, known = _usage_cost(outcome.telemetry, prices)
    return BenchmarkAttempt(
        status=outcome.status, recognition=outcome.recognition, telemetry=outcome.telemetry,
        cost_usd=cost, known_cost_usd=known,
    )


def _portion_groups(records: list[BenchmarkSample]) -> dict[tuple[str, str], list[int]]:
    groups: dict[tuple[str, str], list[int]] = {
        (angle, portion): [] for angle in ANGLES for portion in c.PORTIONS
    }
    for i, record in enumerate(records):
        groups[record.view_angle, record.true_portion].append(i)
    return groups


def _summarize_balanced_portions(
    groups: dict[tuple[str, str], list[int]], predicted_portions: list[str | None],
) -> dict:
    by_angle = {angle: {} for angle in ANGLES}
    accuracies = []
    for (angle, portion), indices in groups.items():
        correct = sum(predicted_portions[i] == portion for i in indices)
        accuracy = correct / len(indices) if indices else None
        by_angle[angle][portion] = {"n": len(indices), "correct": correct, "accuracy": accuracy}
        if accuracy is not None:
            accuracies.append(accuracy)
    return {
        "portion_by_angle_and_label": by_angle,
        "portion_accuracy_angle_portion_balanced": (
            c.mean(accuracies) if len(accuracies) == len(groups) else None
        ),
    }


def _summarize(records: list[BenchmarkSample], mode: Mode, catalogue: dict) -> dict:
    attempts = [record.outcomes[mode] for record in records]
    predictions = [
        c.Prediction(r.dish_id, r.portion, r.topping_ids) if (r := attempt.recognition) else None
        for attempt in attempts
    ]
    metrics = c.score_predictions([record.model_dump() for record in records], predictions, catalogue)
    n = len(attempts)
    vlm_calls = [any(stage.name == "vlm" for stage in attempt.telemetry.stages) for attempt in attempts]
    retakes = sum(attempt.status == "needs_retake" for attempt in attempts)
    costs = [attempt.cost_usd for attempt in attempts if attempt.cost_usd is not None]
    latencies = [attempt.telemetry.latency_ms for attempt in attempts]
    portions = [prediction.portion if prediction else None for prediction in predictions]
    return {
        **metrics,
        **_summarize_balanced_portions(_portion_groups(records), portions),
        "estimate_coverage": (n - metrics["no_estimate"]) / n,
        "retakes": retakes,
        "retake_rate": retakes / n,
        "failures": sum(attempt.status == "failed" for attempt in attempts),
        "unsupported": sum(attempt.status == "unsupported" for attempt in attempts),
        "vlm_usage_rate": sum(vlm_calls) / n,
        "handoff_rate": sum(
            used and attempt.telemetry.reason != "vlm_only"
            for used, attempt in zip(vlm_calls, attempts, strict=True)
        ) / n,
        "confident_wrong_rate": sum(
            attempt.telemetry.reason == "jev_confident" and predicted is not None
            and predicted.dish_id != record.true_dish_id
            for attempt, predicted, record in zip(attempts, predictions, records, strict=True)
        ) / n,
        "latency_ms": {"p50": c.percentile(latencies, 50), "p95": c.percentile(latencies, 95)},
        "complete_cost_scans": len(costs),
        "known_cost_total_usd": sum(attempt.known_cost_usd for attempt in attempts),
        "cost_per_scan_mean_usd": c.mean(costs) if len(costs) == n else None,
    }


def _configuration(engine: VLMEngine) -> dict:
    return {
        "jev_model": settings.JEV_MODEL,
        "jev_dish_min_score": settings.JEV_DISH_MIN_SCORE,
        "jev_image_min_score": settings.JEV_IMAGE_MIN_SCORE,
        "jev_timeout_seconds": settings.JEV_TIMEOUT_SECONDS,
        "vlm_primary": engine.primary.provider_id,
        "vlm_primary_timeout_seconds": engine.primary_timeout_seconds,
        "vlm_fallback": engine.fallback.provider_id if engine.fallback_enabled else None,
        "vlm_fallback_timeout_seconds": engine.fallback_timeout_seconds,
        "openai_reasoning_effort": settings.OPENAI_REASONING_EFFORT,
    }


def _load_samples(balanced_subset: bool) -> tuple[str, list[dict]]:
    version = c.read_json(c.GROUND_TRUTH_FILE)["version"]
    held_out = c.load_split("test")
    by_id = {sample["sample_id"]: sample for sample in held_out}
    if len(held_out) != 30 or len(by_id) != 30:
        raise ValueError("Expected 30 unique samples in the held-out test split.")
    if not balanced_subset:
        return version, held_out

    subset = c.read_json(BALANCED_DATASET)
    if subset["source_split"] != "test" or subset["source_benchmark_version"] != version:
        raise ValueError("The balanced subset must reference the current test benchmark.")
    samples = subset["samples"]
    cells = {(sample["view_angle"], sample["true_portion"]) for sample in samples}
    expected = {(angle, portion) for angle in ANGLES for portion in c.PORTIONS}
    if len(samples) != len(expected) or cells != expected:
        raise ValueError("The balanced subset must contain one sample per angle and portion cell.")
    if any(by_id.get(sample["sample_id"]) != sample for sample in samples):
        raise ValueError("Every balanced subset record must match its current test record.")
    return version, samples


def _prepare(samples: list[dict]) -> list[tuple[BenchmarkSample, c.PreparedImage]]:
    prepared = []
    for index, sample in enumerate(samples):
        raw = c.sample_image_bytes(sample)
        start = time.perf_counter()
        image = c.prepare_image(raw)
        record = BenchmarkSample(
            **sample,
            image_preparation_ms=round((time.perf_counter() - start) * 1000, 1),
            image_resized=image.resized,
            mode_order=MODES if index % 2 == 0 else MODES[::-1],
        )
        prepared.append((record, image))
    return prepared


async def run_benchmark(
    prepared: list[tuple[BenchmarkSample, c.PreparedImage]],
    path: Path,
    catalogue: dict,
    prices: dict,
    engine: VLMEngine,
    benchmark_version: str,
    *,
    balanced_subset: bool = False,
) -> dict:
    output = {
        "task": "TASK-4.1",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "split": "test",
        "selection": "balanced_subset" if balanced_subset else "full_test",
        "benchmark_version": benchmark_version,
        "config": _configuration(engine),
        "prices": prices,
        "planned_samples": len(prepared),
        "complete": False,
        "samples": [],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x", encoding="utf-8") as file:
        json.dump(output, file, ensure_ascii=False, indent=2)
    pipelines = {
        mode: ScanPipeline(catalogue=catalogue, engine=engine, jev_enabled=mode == "jev_first")
        for mode in MODES
    }
    records = []
    try:
        for record, image in prepared:
            records.append(record)
            output["samples"].append(None)
            for mode in record.mode_order:
                record.outcomes[mode] = await _attempt(pipelines[mode], image, prices)
                output["samples"][-1] = record.model_dump(mode="json")
                c.write_json(path, output)
    finally:
        await pipelines["jev_first"].aclose()
    output["summary"] = {mode: _summarize(records, mode, catalogue) for mode in MODES}
    output["complete"] = True
    c.write_json(path, output)
    return output


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dry-run", action="store_true", help="prepare and validate images without API calls")
    parser.add_argument("--balanced-subset", action="store_true", help="run the six-photo balanced test subset")
    parser.add_argument("--out", type=Path, help="override the result path for the selected dataset")
    parser.add_argument("--yes", action="store_true", help="skip the interactive billing prompt")
    parser.add_argument("--vlm-primary-timeout", type=float, metavar="SECONDS",
                        help="override the primary VLM deadline for this run")
    parser.add_argument("--vlm-fallback-timeout", type=float, metavar="SECONDS",
                        help="override the fallback VLM deadline for this run")
    args = parser.parse_args(argv)
    for option, seconds in (
        ("--vlm-primary-timeout", args.vlm_primary_timeout),
        ("--vlm-fallback-timeout", args.vlm_fallback_timeout),
    ):
        if seconds is not None and (not math.isfinite(seconds) or seconds <= 0):
            parser.error(f"{option} must be a finite number greater than zero")

    engine = vlm_engine
    if args.vlm_primary_timeout is not None or args.vlm_fallback_timeout is not None:
        engine = VLMEngine(
            primary_provider=vlm_engine.primary,
            fallback_provider=vlm_engine.fallback,
            fallback_enabled=vlm_engine.fallback_enabled,
            primary_timeout_seconds=(args.vlm_primary_timeout or vlm_engine.primary_timeout_seconds),
            fallback_timeout_seconds=(args.vlm_fallback_timeout or vlm_engine.fallback_timeout_seconds),
        )
    c.setup_logging(False)
    output_path = args.out or (BALANCED_OUT if args.balanced_subset else DEFAULT_OUT)
    try:
        version, samples = _load_samples(args.balanced_subset)
        prepared = _prepare(samples)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        print(f"Could not prepare the held-out images: {exc}")
        return 2
    config = _configuration(engine)
    n = len(prepared)
    selection = " (balanced subset)" if args.balanced_subset else ""
    print(f"TASK-4.1: {n} test images{selection}, benchmark {version}, Jev-first and VLM-only")
    print(f"Dish threshold: {config['jev_dish_min_score']:.2f}, image threshold: {config['jev_image_min_score']:.2f}")
    print(f"VLM primary: {config['vlm_primary']} ({config['vlm_primary_timeout_seconds']:g} s)")
    if config["vlm_fallback"]:
        print(f"VLM fallback: {config['vlm_fallback']} ({config['vlm_fallback_timeout_seconds']:g} s)")
    else:
        print("VLM fallback: disabled")
    records = [record for record, _ in prepared]
    groups = _portion_groups(records)
    print("Held-out portion labels (small / standard / large):")
    for angle in ANGLES:
        counts = " / ".join(str(len(groups[angle, portion])) for portion in c.PORTIONS)
        print(f"  {angle}: {counts}")
    angle_rule = {"45_degree": "standard", "90_degree": "large"}
    baseline = sum(len(groups[angle, portion]) for angle, portion in angle_rule.items())
    baseline_summary = _summarize_balanced_portions(groups, [angle_rule[r.view_angle] for r in records])
    balanced_baseline = baseline_summary["portion_accuracy_angle_portion_balanced"]
    print(f"Angle-only baseline: {baseline}/{len(records)} raw, {c.fmt_pct(balanced_baseline)} balanced")
    print(f"Output: {output_path}")
    prices = c.load_prices()
    jev_key = f"typesafe:{settings.JEV_MODEL}"
    estimates = [
        c.estimate_cost(jev_key, "jev_call1", n, prices),
        c.estimate_cost(jev_key, "jev_call2", n, prices),
        c.estimate_cost(config["vlm_primary"], "vlm", 2 * n, prices),
    ]
    fallback_calls = 0
    if config["vlm_fallback"]:
        fallback_calls = 2 * n
        estimates.append(c.estimate_cost(config["vlm_fallback"], "vlm", fallback_calls, prices))
    print(f"Up to {2 * n} Jev and {2 * n} primary VLM calls, plus {fallback_calls} possible VLM fallback calls.")
    print(f"Estimated cost at those call counts: {c.fmt_usd(c.sum_known(estimates))} USD")
    if args.dry_run:
        print(f"Dry run complete. All {n} images prepared without API calls.")
        return 0
    if output_path.exists():
        print("The output file already exists. Use --out to keep the previous results.")
        return 2
    if not settings.JEV_MODEL or not settings.TYPESAFE_API_KEY or not engine.primary.api_key:
        print("Configure the Jev model and the Jev and primary VLM API keys before running both modes.")
        return 2
    if not c.confirm_billed(args.yes):
        print("Benchmark cancelled.")
        return 0
    try:
        results = asyncio.run(run_benchmark(
            prepared, output_path, load_catalogue(), prices, engine, version,
            balanced_subset=args.balanced_subset,
        ))
    except FileExistsError:
        print("The output file already exists. Use --out to keep the previous results.")
        return 2
    for mode, summary in results["summary"].items():
        print(f"{mode}: {c.fmt_pct(summary['dish_accuracy'])} dish accuracy, "
              f"{summary['retakes']} retakes, {summary['failures']} failures")
        raw_portion = c.fmt_pct(summary["portion_accuracy"])
        balanced_portion = c.fmt_pct(summary["portion_accuracy_angle_portion_balanced"])
        print(f"  Portion accuracy: {raw_portion} raw, {balanced_portion} balanced")
    print(f"Saved: {output_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
