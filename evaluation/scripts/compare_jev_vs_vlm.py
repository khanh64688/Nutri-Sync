"""TASK-1.5 - Jev validation and threshold tuning on the `tune` split (BILLED API calls).

For each of the 30 `tune` images: Jev call 1 (food? usable? which dish/other), Jev call 2
(portion + toppings of Jev's dish) and the VLM engine. Blurred/darkened extras get Jev call 1
only. Raw answers are saved; Jev-first is then simulated offline for every dish threshold, so
one paid run covers the whole threshold grid. The `test` split is never used here (ADR 0007).

Usage (from the repo root):
    just eval-jev --dry-run          # plan, cost estimate, question preview; no API calls
    just eval-jev                    # asks before calling the APIs
    just eval-jev --recompute evaluation/results/jev_vs_vlm.json   # tables again, no calls

Design: docs/adr/0008-evaluation-scripts-vlm-check-and-jev-validation.md
"""

from __future__ import annotations

import argparse
import asyncio
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

import typesafe_sdk

from backend.app.core.config import settings
from backend.app.data.catalogue import load_catalogue
from backend.app.services import jev_service as jq
from backend.app.services.vlm_engine import VLMEngine, build_default_providers
from evaluation.scripts import common as c

SPLIT = "tune"
JEV_EVAL_TIMEOUT_SECONDS = 20.0
DISH_THRESHOLDS = [round(i * 0.05, 2) for i in range(20)]  # 0.00 ... 0.95
IMAGE_THRESHOLDS = [round(i * 0.05, 2) for i in range(1, 20)]  # 0.05 ... 0.95
N_BLURRY = 3
N_DARK = 3
DEFAULT_OUT = c.RESULTS_DIR / "jev_vs_vlm.json"


def parse_args(argv: Optional[list[str]]) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="TASK-1.5: Jev-first vs VLM-only on the tune split (billed).")
    p.add_argument("--limit", type=int, help="only the first N tune images (default all 30)")
    p.add_argument("--no-extras", action="store_true", help="skip the blurry/dark photo-check extras")
    p.add_argument("--dry-run", action="store_true", help="no API calls: show plan, estimate, questions")
    p.add_argument("--yes", action="store_true", help="do not ask before the billed calls")
    p.add_argument("--out", type=Path, default=DEFAULT_OUT, help=f"results file (default {DEFAULT_OUT})")
    p.add_argument("--recompute", type=Path, help="recompute tables from a saved results file, no calls")
    p.add_argument("-v", "--verbose", action="store_true", help="info logs")
    return p.parse_args(argv)


def jev_price_key() -> str:
    return f"typesafe:{settings.JEV_MODEL}"


# ==============================================================================
# Collection (billed)
# ==============================================================================


def _usage_dict(usage: Any) -> Optional[dict]:
    if usage is None:
        return None
    return {"input_tokens": usage.input_tokens, "output_tokens": usage.output_tokens}


async def _jev_call(jev: jq.JevClient, image: bytes, questions: dict, parse, prices: dict) -> dict:
    start = time.perf_counter()
    try:
        response, latency = await jev.ask(image, questions)
        parsed = parse(response)
    except Exception as exc:  # noqa: BLE001 - every failure is a data point
        return {"ok": False, "error": c.short_error(exc),
                "latency_ms": round((time.perf_counter() - start) * 1000, 1)}
    usage = _usage_dict(getattr(response, "usage", None))
    return {
        "ok": True,
        "latency_ms": latency,
        "model": getattr(response, "model", None),
        "usage": usage,
        "cost_usd": c.cost_usd(jev_price_key(), (usage or {}).get("input_tokens"),
                               (usage or {}).get("output_tokens"), prices),
        **parsed,
    }


async def _vlm_call(engine: VLMEngine, prepared: c.PreparedImage, catalogue: dict, prices: dict) -> dict:
    start = time.perf_counter()
    try:
        result = await engine.analyze_meal_image(prepared.data, mime_type=prepared.mime_type)
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "error": c.short_error(exc),
                "latency_ms": round((time.perf_counter() - start) * 1000, 1)}
    a = result.analysis
    usage = result.usage
    return {
        "ok": True,
        "provider_used": result.provider_used,
        "is_fallback": result.is_fallback,
        "latency_ms": result.latency_ms,
        "usage": usage.model_dump() if usage else None,
        "cost_usd": c.cost_usd(result.provider_used, usage.input_tokens if usage else None,
                               usage.output_tokens if usage else None, prices),
        "dish_id": a.dish_id,
        "dish_name": a.dish_name,
        "in_catalogue": a.dish_id in catalogue,
        "portion": a.detected_portion.value,
        "confidence": a.confidence,
        "modifiers_detected": a.modifiers_detected,
        "toppings": c.valid_toppings(a.dish_id, a.modifiers_detected, catalogue),
    }


async def run_sample(
    sample: dict, prepared: c.PreparedImage, jev: jq.JevClient, engine: VLMEngine,
    catalogue: dict, q1: dict, prices: dict,
) -> dict:
    record: dict[str, Any] = {
        "sample_id": sample["sample_id"],
        "image_name": sample["image_name"],
        "true_dish_id": sample["true_dish_id"],
        "true_portion": sample["true_portion"],
        "true_toppings": sample["true_toppings"],
        "true_calories": sample["true_calories"],
        "dish_type": sample["dish_type"],
        "image": {"width": prepared.width, "height": prepared.height, "resized": prepared.resized},
    }
    call1 = await _jev_call(jev, prepared.data, q1, lambda r: jq.parse_photo_and_dish(r, catalogue), prices)
    record["jev_call1"] = call1
    record["jev_call2"] = None
    if call1["ok"] and call1["dish"] != jq.OTHER_DISH:
        dish = catalogue[call1["dish"]]
        record["jev_call2"] = await _jev_call(
            jev, prepared.data, jq.build_portion_and_toppings_questions(dish),
            lambda r: jq.parse_portion_and_toppings(r, dish), prices,
        )
    record["vlm"] = await _vlm_call(engine, prepared, catalogue, prices)
    return record


async def run_extra(extra: c.Extra, prepared: c.PreparedImage, jev: jq.JevClient,
                    catalogue: dict, q1: dict, prices: dict) -> dict:
    call1 = await _jev_call(jev, prepared.data, q1, lambda r: jq.parse_photo_and_dish(r, catalogue), prices)
    return {"extra_id": extra.extra_id, "expected": extra.expected, "source": extra.source, "jev_call1": call1}


# ==============================================================================
# Offline analysis (no calls) - also used by --recompute
# ==============================================================================


def _vlm_prediction(vlm: Optional[dict]) -> Optional[c.Prediction]:
    if not vlm or not vlm.get("ok"):
        return None
    return c.Prediction(vlm["dish_id"], vlm["portion"], list(vlm.get("toppings", [])))


def simulate_jev_first(record: dict, threshold: float) -> dict:
    """Route one image as the scan pipeline would, for a dish threshold (retake rule ignored)."""
    c1, c2, vlm = record.get("jev_call1"), record.get("jev_call2"), record.get("vlm")
    latency_parts: list[Optional[float]] = [c1.get("latency_ms") if c1 else None]
    cost_parts: list[Optional[float]] = [c1.get("cost_usd") if c1 else None]

    confident = (
        c1 is not None and c1.get("ok")
        and c1["dish"] != jq.OTHER_DISH
        and c1["dish_confidence"] >= threshold
    )
    if confident:
        latency_parts.append(c2.get("latency_ms") if c2 else None)
        cost_parts.append(c2.get("cost_usd") if c2 else None)
        if c2 and c2.get("ok"):
            return {
                "source": "jev",
                "prediction": c.Prediction(c1["dish"], c2["portion"], list(c2["toppings"])),
                "confident_wrong": c1["dish"] != record["true_dish_id"],
                "latency_ms": c.sum_known(latency_parts),
                "cost_usd": c.sum_known(cost_parts),
            }
    # Hand-off: Jev error, `other`, low score, or call-2 error -> VLM.
    latency_parts.append(vlm.get("latency_ms") if vlm else None)
    cost_parts.append(vlm.get("cost_usd") if vlm else None)
    return {
        "source": "vlm",
        "prediction": _vlm_prediction(vlm),
        "confident_wrong": False,
        "latency_ms": c.sum_known(latency_parts),
        "cost_usd": c.sum_known(cost_parts),
    }


def _row(samples: list[dict], outcomes: list[dict], catalogue: dict) -> dict:
    scores = c.score_predictions(samples, [o["prediction"] for o in outcomes], catalogue)
    n = len(outcomes)
    latencies = [o["latency_ms"] for o in outcomes if o["latency_ms"] is not None]
    costs = [o["cost_usd"] for o in outcomes if o["cost_usd"] is not None]
    return {
        **scores,
        "handoff_rate": sum(o["source"] == "vlm" for o in outcomes) / n if n else None,
        "confident_wrong_rate": sum(o["confident_wrong"] for o in outcomes) / n if n else None,
        "failures": sum(o["prediction"] is None for o in outcomes),
        "latency_p50_ms": c.percentile(latencies, 50),
        "latency_p95_ms": c.percentile(latencies, 95),
        "cost_per_scan_mean_usd": c.mean(costs) if len(costs) == n else None,
    }


def threshold_sweep(records: list[dict], catalogue: dict) -> list[dict]:
    rows = []
    for t in DISH_THRESHOLDS:
        outcomes = [simulate_jev_first(r, t) for r in records]
        rows.append({"threshold": t, **_row(records, outcomes, catalogue)})
    return rows


def vlm_only_row(records: list[dict], catalogue: dict) -> dict:
    outcomes = []
    for r in records:
        vlm = r.get("vlm") or {}
        outcomes.append({
            "source": "vlm",
            "prediction": _vlm_prediction(vlm),
            "confident_wrong": False,
            "latency_ms": vlm.get("latency_ms"),
            "cost_usd": vlm.get("cost_usd"),
        })
    row = _row(records, outcomes, catalogue)
    row["parse_failures"] = sum(1 for r in records if not (r.get("vlm") or {}).get("ok"))
    return row


def jev_raw_stats(records: list[dict]) -> dict:
    """Jev on its own: top-1, top-3 (dish + alternatives), errors, latency per call."""
    c1s = [r.get("jev_call1") or {} for r in records]
    ok = [(r, c1) for r, c1 in zip(records, c1s) if c1.get("ok")]
    n = len(records)
    top1 = sum(c1["dish"] == r["true_dish_id"] for r, c1 in ok)
    top3 = sum(r["true_dish_id"] in [c1["dish"], *c1["alternatives"][:2]] for r, c1 in ok)
    c2s = [r.get("jev_call2") for r in records if r.get("jev_call2")]
    lat1 = [c1["latency_ms"] for _, c1 in ok]
    lat2 = [x["latency_ms"] for x in c2s if x.get("ok")]
    return {
        "n": n,
        "call1_errors": n - len(ok),
        "call2_errors": sum(1 for x in c2s if not x.get("ok")),
        "dish_top1_accuracy": top1 / n if n else None,
        "dish_top3_accuracy": top3 / n if n else None,
        "answered_other": sum(c1["dish"] == jq.OTHER_DISH for _, c1 in ok),
        "not_food_flags": sum(c1["is_food"] < jq.YES_THRESHOLD for _, c1 in ok),
        "call1_latency_p50_ms": c.percentile(lat1, 50),
        "call1_latency_p95_ms": c.percentile(lat1, 95),
        "call2_latency_p50_ms": c.percentile(lat2, 50),
        "call2_latency_p95_ms": c.percentile(lat2, 95),
        # The model each response reports; more than one means Jev changed during the run.
        "models_seen": sorted({x.get("model") for x in [*(c1 for _, c1 in ok), *c2s] if x.get("model")}),
    }


def recommend_dish_threshold(rows: list[dict]) -> Optional[dict]:
    """Highest dish accuracy; ties -> lowest threshold (fewest hand-offs)."""
    candidates = [r for r in rows if r["dish_accuracy"] is not None]
    if not candidates:
        return None
    best = max(r["dish_accuracy"] for r in candidates)
    return min((r for r in candidates if r["dish_accuracy"] == best), key=lambda r: r["threshold"])


def image_threshold_analysis(records: list[dict], extras: list[dict]) -> dict:
    """How well the `usable` probability separates real photos from bad extras."""
    good = [r["jev_call1"]["usable_prob"] for r in records if (r.get("jev_call1") or {}).get("ok")]
    bad = [e["jev_call1"]["usable_prob"] for e in extras
           if (e.get("jev_call1") or {}).get("ok") and e["expected"] != "not_food"]
    not_food = [e["jev_call1"]["is_food"] for e in extras
                if (e.get("jev_call1") or {}).get("ok") and e["expected"] == "not_food"]
    rows = []
    for t in IMAGE_THRESHOLDS:
        false_retake = sum(p < t for p in good) / len(good) if good else None
        caught = sum(p < t for p in bad) / len(bad) if bad else None
        rows.append({"threshold": t, "false_retake_rate": false_retake, "bad_caught_rate": caught})
    suggested = None
    scored = [r for r in rows if r["false_retake_rate"] is not None and r["bad_caught_rate"] is not None]
    if scored:
        best = max(r["bad_caught_rate"] - r["false_retake_rate"] for r in scored)
        suggested = min((r for r in scored if r["bad_caught_rate"] - r["false_retake_rate"] == best),
                        key=lambda r: r["threshold"])
    return {
        "real_usable_prob": {"n": len(good), "min": min(good) if good else None, "p50": c.percentile(good, 50)},
        "bad_usable_prob": {"n": len(bad), "max": max(bad) if bad else None, "p50": c.percentile(bad, 50)},
        "not_food_is_food_prob": not_food,
        "rows": rows,
        "suggested": suggested,
    }


def analyse(records: list[dict], extras: list[dict], catalogue: dict) -> dict:
    sweep = threshold_sweep(records, catalogue)
    return {
        "vlm_only": vlm_only_row(records, catalogue),
        "jev_raw": jev_raw_stats(records),
        "dish_threshold_sweep": sweep,
        "suggested_dish_threshold": recommend_dish_threshold(sweep),
        "image_threshold": image_threshold_analysis(records, extras),
    }


def print_report(summary: dict) -> None:
    v, j = summary["vlm_only"], summary["jev_raw"]
    print("\n=== TASK-1.5: VLM-only (baseline) ===")
    print(f"dish {c.fmt_pct(v['dish_accuracy'])} | portion {c.fmt_pct(v['portion_accuracy'])} | "
          f"toppings P/R {c.fmt_pct(v['topping_precision'])}/{c.fmt_pct(v['topping_recall'])} | "
          f"kcal MAPE {c.fmt_num(v['calorie_mape'], 1, '%')} | P50/P95 "
          f"{c.fmt_num(v['latency_p50_ms'], 0)}/{c.fmt_num(v['latency_p95_ms'], 0)} ms | "
          f"cost {c.fmt_usd(v['cost_per_scan_mean_usd'])} | failures {v['parse_failures']}")

    print("\n=== Jev on its own ===")
    print(f"top-1 {c.fmt_pct(j['dish_top1_accuracy'])} | top-3 {c.fmt_pct(j['dish_top3_accuracy'])} | "
          f"'other' {j['answered_other']} | not-food flags {j['not_food_flags']} | errors call1/call2 "
          f"{j['call1_errors']}/{j['call2_errors']} | call1 P50/P95 {c.fmt_num(j['call1_latency_p50_ms'], 0)}/"
          f"{c.fmt_num(j['call1_latency_p95_ms'], 0)} ms | call2 P50/P95 {c.fmt_num(j['call2_latency_p50_ms'], 0)}/"
          f"{c.fmt_num(j['call2_latency_p95_ms'], 0)} ms")
    print(f"Jev version(s) that answered: {', '.join(j['models_seen']) or 'not reported'}"
          + ("  <- changed during the run!" if len(j["models_seen"]) > 1 else ""))

    print("\n=== Jev-first by JEV_DISH_MIN_SCORE (simulated from the saved answers) ===")
    print(f"{'t':>5} {'dish':>7} {'conf-wrong':>10} {'hand-off':>9} {'portion':>8} {'top P':>7} {'top R':>7} "
          f"{'MAPE':>7} {'P50 ms':>7} {'P95 ms':>7} {'cost/scan':>11}")
    for r in summary["dish_threshold_sweep"]:
        print(f"{r['threshold']:>5.2f} {c.fmt_pct(r['dish_accuracy']):>7} {c.fmt_pct(r['confident_wrong_rate']):>10} "
              f"{c.fmt_pct(r['handoff_rate']):>9} {c.fmt_pct(r['portion_accuracy']):>8} "
              f"{c.fmt_pct(r['topping_precision']):>7} {c.fmt_pct(r['topping_recall']):>7} "
              f"{c.fmt_num(r['calorie_mape'], 1, '%'):>7} {c.fmt_num(r['latency_p50_ms'], 0):>7} "
              f"{c.fmt_num(r['latency_p95_ms'], 0):>7} {c.fmt_usd(r['cost_per_scan_mean_usd']):>11}")
    s = summary["suggested_dish_threshold"]
    if s:
        print(f"\nSuggested JEV_DISH_MIN_SCORE = {s['threshold']:.2f} (dish {c.fmt_pct(s['dish_accuracy'])}, "
              f"confident-wrong {c.fmt_pct(s['confident_wrong_rate'])}, hand-off {c.fmt_pct(s['handoff_rate'])})")

    im = summary["image_threshold"]
    print("\n=== Photo check (JEV_IMAGE_MIN_SCORE) ===")
    print(f"real photos usable_prob: n={im['real_usable_prob']['n']} min={c.fmt_num(im['real_usable_prob']['min'], 2)}"
          f" | bad extras usable_prob: n={im['bad_usable_prob']['n']} max={c.fmt_num(im['bad_usable_prob']['max'], 2)}")
    if im["not_food_is_food_prob"]:
        print(f"not-food extras is_food prob: {[round(p, 2) for p in im['not_food_is_food_prob']]}")
    sug = im["suggested"]
    if sug:
        print(f"Suggested JEV_IMAGE_MIN_SCORE = {sug['threshold']:.2f} (false retakes "
              f"{c.fmt_pct(sug['false_retake_rate'])}, bad photos caught {c.fmt_pct(sug['bad_caught_rate'])})")
    else:
        print("No image-threshold suggestion (needs extras with answers).")
    print("\nThe suggestions are a starting point: choose the values, then record them in ADR 0005.")


# ==============================================================================
# Main
# ==============================================================================


def _preview_questions(catalogue: dict) -> None:
    q1 = jq.build_photo_and_dish_questions(catalogue)
    print("  Jev call 1 questions:")
    for name, q in q1.items():
        options = f" ({len(q.criteria)} options)" if getattr(q, "criteria", None) else ""
        print(f"    - {name} [{q.type}]{options}: {q.instructions}")
    sizes = [len(jq.build_portion_and_toppings_questions(d)) for d in catalogue.values()]
    print(f"  Jev call 2: portion + {min(sizes) - 1}-{max(sizes) - 1} topping questions per dish "
          f"(built for all {len(catalogue)} dishes)")


async def _collect(
    samples: list[dict], prepared: list[c.PreparedImage], extras: list[c.Extra],
    extras_prepared: list[c.PreparedImage], jev: jq.JevClient, engine: VLMEngine,
    catalogue: dict, prices: dict, out: Path, header: dict,
) -> tuple[list[dict], list[dict]]:
    q1 = jq.build_photo_and_dish_questions(catalogue)
    records: list[dict] = []
    extra_records: list[dict] = []
    try:
        available = await jev.available_models()
        names = [m["name"] for m in available]
        print("Jev models on this account:")
        for m in available:
            print(f"  - {m['name']} ({m['release_date'] or 'no date'}): {m['description'] or ''}")
        if settings.JEV_MODEL not in names:
            raise SystemExit(
                f"JEV_MODEL '{settings.JEV_MODEL}' is not available to this account. "
                f"Available: {', '.join(names) or '(none)'}. Set one of them in .env."
            )
        # No pinned versions exist: keep the list with the results (ADR 0008).
        header["config"]["jev_models_available"] = available
        for i, (sample, img) in enumerate(zip(samples, prepared), start=1):
            rec = await run_sample(sample, img, jev, engine, catalogue, q1, prices)
            records.append(rec)
            c1, vlm = rec["jev_call1"], rec["vlm"]
            jev_txt = f"{c1['dish']} ({c1['dish_confidence']:.2f})" if c1["ok"] else f"ERR {c1['error']}"
            vlm_txt = vlm["dish_id"] if vlm["ok"] else f"ERR {vlm['error']}"
            print(f"[{i}/{len(samples)}] {sample['sample_id']} true={sample['true_dish_id']} | "
                  f"jev={jev_txt} | vlm={vlm_txt}")
            c.write_json(out, {**header, "samples": records, "extras": extra_records, "summary": None})
        for extra, img in zip(extras, extras_prepared):
            rec = await run_extra(extra, img, jev, catalogue, q1, prices)
            extra_records.append(rec)
            c1 = rec["jev_call1"]
            txt = (f"usable={c1['usable_prob']:.2f} quality={c1['photo_quality']} food={c1['is_food']:.2f}"
                   if c1["ok"] else f"ERR {c1['error']}")
            print(f"[extra] {extra.extra_id} expected={extra.expected} | {txt}")
            c.write_json(out, {**header, "samples": records, "extras": extra_records, "summary": None})
    finally:
        await jev.aclose()
    return records, extra_records


def main(argv: Optional[list[str]] = None, jev_client: Optional[jq.JevClient] = None,
         engine: Optional[VLMEngine] = None) -> int:
    """`jev_client` / `engine` can be injected by tests (fakes, no network)."""
    args = parse_args(argv)
    c.setup_logging(args.verbose)
    catalogue = load_catalogue()

    if args.recompute:
        data = c.read_json(args.recompute)
        summary = analyse(data["samples"], data.get("extras", []), catalogue)
        c.write_json(args.recompute, {**data, "summary": summary})
        print_report(summary)
        return 0

    samples = c.load_split(SPLIT)
    if args.limit is not None:
        samples = samples[: max(0, args.limit)]
    if not samples:
        print("No images selected.")
        return 2
    prepared = [c.prepare_image(c.sample_image_bytes(s)) for s in samples]
    extras = [] if args.no_extras else c.build_extras(samples, N_BLURRY, N_DARK)
    extras_prepared = [c.prepare_image(e.raw) for e in extras]
    primary, fallback = build_default_providers()
    prices = c.load_prices()

    n, n_extra = len(samples), len(extras)
    est_jev = c.sum_known([
        c.estimate_cost(jev_price_key(), "jev_call1", n + n_extra, prices),
        c.estimate_cost(jev_price_key(), "jev_call2", n, prices),
    ])
    est_vlm = c.estimate_cost(primary.provider_id, "vlm", n, prices)
    print(f"TASK-1.5 Jev validation - {n} '{SPLIT}' images "
          f"({sum(p.resized for p in prepared)} resized to fit Jev's limits) + {n_extra} photo-check extras")
    print(f"  Jev       : {settings.JEV_MODEL} (timeout {JEV_EVAL_TIMEOUT_SECONDS:.0f}s, no retries, "
          f"typesafe-sdk {typesafe_sdk.__version__})")
    print(f"  VLM       : {primary.provider_id} -> "
          f"{fallback.provider_id if settings.VLM_FALLBACK_ENABLED else 'no fallback'} (production timeouts)")
    print(f"  calls     : Jev up to {2 * n + n_extra}, VLM {n} (+ fallbacks)")
    print(f"  estimate  : Jev ~{c.fmt_usd(est_jev)}, VLM ~{c.fmt_usd(est_vlm)} (rough; real cost from usage)")
    print(f"  results   : {args.out}")
    _preview_questions(catalogue)

    has_jev_key = bool(settings.TYPESAFE_API_KEY) or jev_client is not None
    if args.dry_run:
        print(f"  API keys  : TYPESAFE_API_KEY {'set' if settings.TYPESAFE_API_KEY else 'missing'}, "
              f"{primary.provider_id} {'set' if primary.api_key else 'missing'}")
        print("Dry run: no API calls made.")
        return 0
    if not has_jev_key:
        print("Missing TYPESAFE_API_KEY. Set it in .env (see .env.example).")
        return 2
    if engine is None and not primary.api_key:
        print(f"Missing API key for {primary.provider_id}. Set it in .env (see .env.example).")
        return 2
    if not c.confirm_billed(args.yes):
        print("Cancelled; no API calls made.")
        return 1

    jev = jev_client or jq.JevClient(settings.TYPESAFE_API_KEY, settings.JEV_MODEL, JEV_EVAL_TIMEOUT_SECONDS)
    engine = engine or VLMEngine(primary_provider=primary, fallback_provider=fallback)
    header = {
        "task": "TASK-1.5",
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "split": SPLIT,
        "config": {
            "jev_model": settings.JEV_MODEL,
            "jev_timeout_seconds": JEV_EVAL_TIMEOUT_SECONDS,
            "typesafe_sdk": typesafe_sdk.__version__,
            "vlm_primary": f"{engine.primary.provider_id} ({engine.primary_timeout_seconds}s)",
            "vlm_fallback": (f"{engine.fallback.provider_id} ({engine.fallback_timeout_seconds}s)"
                             if engine.fallback_enabled else "disabled"),
        },
    }
    try:
        records, extra_records = asyncio.run(_collect(
            samples, prepared, extras, extras_prepared, jev, engine, catalogue, prices, args.out, header))
    except KeyboardInterrupt:
        print(f"\nInterrupted; partial results kept in {args.out}")
        return 130
    summary = analyse(records, extra_records, catalogue)
    c.write_json(args.out, {**header, "samples": records, "extras": extra_records, "summary": summary})
    print_report(summary)
    print(f"\nSaved: {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
