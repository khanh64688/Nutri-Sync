"""TASK-1.4 - Standalone VLM check on real benchmark photos (BILLED API calls).

Sends the first N images of the `tune` split (default 10) through the VLM engine as configured
in .env, and records whether each answer parses into VLMMealAnalysis, latency, the provider that
answered, token usage and cost. Done criterion: 100% parse success (exit code 1 otherwise).

Usage (from the repo root):
    just eval-vlm --dry-run                  # plan + cost estimate, no API calls
    just eval-vlm                            # asks before calling the APIs
    just eval-vlm --slot primary             # call only the primary model (60 s timeout)
    just eval-vlm --recompute evaluation/results/vlm_standalone.json

Design: docs/adr/0008-evaluation-scripts-vlm-check-and-jev-validation.md
"""

from __future__ import annotations

import argparse
import asyncio
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Awaitable, Callable, Optional

from backend.app.core.config import settings
from backend.app.services.vlm_engine import (
    BaseVLMProvider,
    VLMEngine,
    VLMInferenceResult,
    build_default_providers,
)
from evaluation.scripts import common as c

DEFAULT_LIMIT = 10
DIRECT_TIMEOUT_SECONDS = 60.0
SPLIT = "tune"

# A runner analyses one image and returns a VLMInferenceResult (engine) or raises.
Runner = Callable[[bytes, str], Awaitable[VLMInferenceResult]]


def parse_args(argv: Optional[list[str]]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="TASK-1.4: VLM check on benchmark photos (billed).")
    p.add_argument("--limit", type=int, default=DEFAULT_LIMIT, help="number of tune images (default 10)")
    p.add_argument(
        "--slot",
        choices=("engine", "primary", "fallback"),
        default="engine",
        help="engine = as in production (primary, then fallback); primary/fallback = that model only",
    )
    p.add_argument("--dry-run", action="store_true", help="no API calls: show plan and cost estimate")
    p.add_argument("--yes", action="store_true", help="do not ask before the billed calls")
    p.add_argument("--out", type=Path, help="results file (default evaluation/results/vlm_standalone[_slot].json)")
    p.add_argument("--recompute", type=Path, help="recompute the summary from a saved results file, no calls")
    p.add_argument("-v", "--verbose", action="store_true", help="info logs")
    return p.parse_args(argv)


def default_out(slot: str) -> Path:
    suffix = "" if slot == "engine" else f"_{slot}"
    return c.RESULTS_DIR / f"vlm_standalone{suffix}.json"


def describe_target(slot: str, primary: BaseVLMProvider, fallback: BaseVLMProvider) -> list[str]:
    if slot == "engine":
        lines = [
            f"primary : {primary.provider_id} (timeout {settings.VLM_PRIMARY_TIMEOUT_SECONDS}s)",
        ]
        if settings.VLM_FALLBACK_ENABLED:
            lines.append(f"fallback: {fallback.provider_id} (timeout {settings.VLM_FALLBACK_TIMEOUT_SECONDS}s)")
        else:
            lines.append("fallback: disabled")
        return lines
    provider = primary if slot == "primary" else fallback
    return [f"{slot} only: {provider.provider_id} (timeout {DIRECT_TIMEOUT_SECONDS:.0f}s, no fallback)"]


def providers_to_call(slot: str, primary: BaseVLMProvider, fallback: BaseVLMProvider) -> list[BaseVLMProvider]:
    if slot == "engine":
        return [primary] + ([fallback] if settings.VLM_FALLBACK_ENABLED else [])
    return [primary if slot == "primary" else fallback]


def build_runner(slot: str, primary: BaseVLMProvider, fallback: BaseVLMProvider) -> Runner:
    """Engine as configured, or one provider called directly with a generous timeout."""
    if slot == "engine":
        engine = VLMEngine(primary_provider=primary, fallback_provider=fallback)
        return lambda data, mime: engine.analyze_meal_image(data, mime_type=mime)

    provider = primary if slot == "primary" else fallback

    async def run(data: bytes, mime: str) -> VLMInferenceResult:
        start = time.perf_counter()
        analysis, usage = await asyncio.wait_for(
            provider.analyze_image_with_usage(data, mime_type=mime), timeout=DIRECT_TIMEOUT_SECONDS
        )
        return VLMInferenceResult(
            analysis=analysis,
            provider_used=provider.provider_id,
            latency_ms=round((time.perf_counter() - start) * 1000, 1),
            is_fallback=False,
            usage=usage,
        )

    return run


def image_info(prepared: c.PreparedImage) -> dict:
    return {
        "width": prepared.width,
        "height": prepared.height,
        "bytes": len(prepared.data),
        "mime_type": prepared.mime_type,
        "resized": prepared.resized,
    }


async def run_one(sample: dict, prepared: c.PreparedImage, runner: Runner, prices: dict) -> dict:
    record: dict[str, Any] = {
        "sample_id": sample["sample_id"],
        "image_name": sample["image_name"],
        "true_dish_id": sample["true_dish_id"],
        "image": image_info(prepared),
        "ok": False,
        "error": None,
    }
    start = time.perf_counter()
    try:
        result = await runner(prepared.data, prepared.mime_type)
    except Exception as exc:  # noqa: BLE001 - every failure is a data point
        record["error"] = c.short_error(exc)
        record["latency_ms"] = round((time.perf_counter() - start) * 1000, 1)
        return record
    usage = result.usage
    a = result.analysis
    record.update(
        {
            "ok": True,
            "provider_used": result.provider_used,
            "is_fallback": result.is_fallback,
            "latency_ms": result.latency_ms,
            "usage": usage.model_dump() if usage else None,
            "cost_usd": c.cost_usd(
                result.provider_used,
                usage.input_tokens if usage else None,
                usage.output_tokens if usage else None,
                prices,
            ),
            "prediction": {
                "dish_id": a.dish_id,
                "dish_name": a.dish_name,
                "dish_type": a.dish_type.value,
                "portion": a.detected_portion.value,
                "confidence": a.confidence,
                "modifiers_detected": a.modifiers_detected,
            },
        }
    )
    return record


def summarize(records: list[dict]) -> dict:
    ok = [r for r in records if r["ok"]]
    latencies = [r["latency_ms"] for r in ok]
    costs = [r["cost_usd"] for r in ok if r.get("cost_usd") is not None]
    n = len(records)
    return {
        "n": n,
        "parsed_ok": len(ok),
        "parse_success_rate": len(ok) / n if n else None,
        "errors": [{"sample_id": r["sample_id"], "error": r["error"]} for r in records if not r["ok"]],
        "latency_ms": {
            "p50": c.percentile(latencies, 50),
            "p95": c.percentile(latencies, 95),
            "max": max(latencies) if latencies else None,
        },
        "providers_used": dict(Counter(r["provider_used"] for r in ok)),
        "fallback_count": sum(1 for r in ok if r.get("is_fallback")),
        "dish_accuracy": (sum(r["prediction"]["dish_id"] == r["true_dish_id"] for r in ok) / len(ok)) if ok else None,
        "cost_per_scan_mean_usd": c.mean(costs),
        "cost_total_usd": sum(costs) if costs else None,
        "cost_known_for": len(costs),
    }


def print_summary(summary: dict) -> None:
    lat = summary["latency_ms"]
    print("\n=== TASK-1.4 summary ===")
    print(f"parsed OK        : {summary['parsed_ok']}/{summary['n']} ({c.fmt_pct(summary['parse_success_rate'])})"
          "  [target 100%]")
    print(f"latency P50/P95  : {c.fmt_num(lat['p50'], 0, ' ms')} / {c.fmt_num(lat['p95'], 0, ' ms')}"
          f"  (max {c.fmt_num(lat['max'], 0, ' ms')})")
    print(f"providers used   : {summary['providers_used']}  (fallback {summary['fallback_count']}x)")
    print(f"dish accuracy    : {c.fmt_pct(summary['dish_accuracy'])}  (informational, 10 images)")
    print(f"cost per scan    : {c.fmt_usd(summary['cost_per_scan_mean_usd'])} mean"
          f"  (known for {summary['cost_known_for']} scans; PRD target ≤ $0.0008)")
    for err in summary["errors"]:
        print(f"  FAILED {err['sample_id']}: {err['error']}")


def exit_code(summary: dict) -> int:
    return 0 if summary["n"] and summary["parsed_ok"] == summary["n"] else 1


async def run_all(
    samples: list[dict], prepared: list[c.PreparedImage], runner: Runner, prices: dict, out: Path, header: dict
) -> list[dict]:
    records: list[dict] = []
    for i, (sample, img) in enumerate(zip(samples, prepared), start=1):
        record = await run_one(sample, img, runner, prices)
        records.append(record)
        status = f"OK  {record['provider_used']} {record['latency_ms']:.0f} ms -> {record['prediction']['dish_id']}" \
            if record["ok"] else f"ERR {record['error']}"
        print(f"[{i}/{len(samples)}] {sample['sample_id']} {status}")
        c.write_json(out, {**header, "records": records, "summary": None})
    return records


def main(argv: Optional[list[str]] = None) -> int:
    args = parse_args(argv)
    c.setup_logging(args.verbose)

    if args.recompute:
        data = c.read_json(args.recompute)
        summary = summarize(data["records"])
        print_summary(summary)
        c.write_json(args.recompute, {**data, "summary": summary})
        return exit_code(summary)

    samples = c.load_split(SPLIT)[: max(0, args.limit)]
    if not samples:
        print("No images selected (--limit must be > 0).")
        return 2
    prepared = [c.prepare_image(c.sample_image_bytes(s)) for s in samples]
    primary, fallback = build_default_providers()
    prices = c.load_prices()
    out = args.out or default_out(args.slot)

    to_call = providers_to_call(args.slot, primary, fallback)
    first = to_call[0]
    estimate = c.estimate_cost(first.provider_id, "vlm", len(samples), prices)
    print(f"TASK-1.4 VLM check - {len(samples)} '{SPLIT}' images "
          f"({sum(p.resized for p in prepared)} resized to fit Jev's limits)")
    for line in describe_target(args.slot, primary, fallback):
        print(f"  {line}")
    print(f"  calls     : {len(samples)} (+ up to {len(samples)} fallback calls)" if args.slot == "engine"
          else f"  calls     : {len(samples)}")
    print(f"  estimate  : ~{c.fmt_usd(estimate)} for {first.provider_id} (rough; real cost from usage)")
    print(f"  results   : {out}")

    missing = [p.provider_id for p in to_call if not p.api_key]
    if args.dry_run:
        print(f"  API keys  : {'missing for ' + ', '.join(missing) if missing else 'set'}")
        print("Dry run: no API calls made.")
        return 0
    if not first.api_key:
        print(f"Missing API key for {first.provider_id}. Set it in .env (see .env.example).")
        return 2
    if missing:
        print(f"Warning: no API key for {', '.join(missing)}; failures cannot fall back.")
    if not c.confirm_billed(args.yes):
        print("Cancelled; no API calls made.")
        return 1

    header = {
        "task": "TASK-1.4",
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "split": SPLIT,
        "slot": args.slot,
        "target": describe_target(args.slot, primary, fallback),
    }
    runner = build_runner(args.slot, primary, fallback)
    try:
        records = asyncio.run(run_all(samples, prepared, runner, prices, out, header))
    except KeyboardInterrupt:
        print(f"\nInterrupted; partial results kept in {out}")
        return 130
    summary = summarize(records)
    c.write_json(out, {**header, "records": records, "summary": summary})
    print_summary(summary)
    print(f"\nSaved: {out}")
    return exit_code(summary)


if __name__ == "__main__":
    raise SystemExit(main())
