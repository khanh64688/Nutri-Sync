"""TASK-4.2: score the saved paired benchmark and export figures without inference."""

from __future__ import annotations

import argparse
import math
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from backend.app.core.config import ROOT_DIR
from backend.app.data.catalogue import load_catalogue
from evaluation.scripts import common as c
from evaluation.scripts import run_benchmark as runner

MODES = runner.MODES
MODE_LABELS = {"jev_first": "Jev-first", "vlm_only": "VLM-only"}
COLORS = {"jev_first": "#216A77", "vlm_only": "#A35F34"}
TYPES = {"dry_dish": "Món khô", "soup_dish": "Món nước", "snack": "Ăn nhẹ"}
PORTION_LABELS = {"small": "Nhỏ", "standard": "Vừa", "large": "Lớn", "missing": "Thiếu"}
ERROR_GROUPS = {
    "no_response": "Không có phản hồi",
    "retake": "Chụp lại",
    "unsupported": "Ngoài danh mục",
    "wrong_dish": "Sai món",
    "wrong_portion": "Chỉ sai khẩu phần",
    "wrong_toppings": "Chỉ sai phần thêm",
    "wrong_both": "Sai khẩu phần và phần thêm",
    "full_match": "Khớp cả ba trường",
}


def load_run(path: Path, *, balanced: bool, catalogue: dict) -> tuple[dict, list[runner.BenchmarkSample]]:
    """Reject partial, mismatched or stale-label runs before producing any statistics."""
    raw = c.read_json(path)
    version, expected = runner._load_samples(balanced)
    selection = "balanced_subset" if balanced else "full_test"
    if (raw.get("task"), raw.get("split"), raw.get("selection"), raw.get("benchmark_version")) != (
        "TASK-4.1", "test", selection, version,
    ) or raw.get("complete") is not True or raw.get("planned_samples") != len(expected):
        raise ValueError(f"{path}: expected a complete {selection} run for benchmark {version}.")
    records = [runner.BenchmarkSample.model_validate(sample) for sample in raw["samples"]]
    by_id = {record.sample_id: record for record in records}
    if len(records) != len(expected) or set(by_id) != {sample["sample_id"] for sample in expected}:
        raise ValueError(f"{path}: run membership does not match the expected selection.")
    for sample in expected:
        record = by_id[sample["sample_id"]]
        fields = ("image_name", "true_dish_id", "true_portion", "true_toppings", "true_calories",
                  "dish_type", "view_angle")
        if any(getattr(record, field) != sample[field] for field in fields):
            raise ValueError(f"{path}: reference mismatch for {record.sample_id}.")
        if set(record.outcomes) != set(MODES):
            raise ValueError(f"{path}: missing paired outcome for {record.sample_id}.")
        if c.nominal_calories(catalogue[record.true_dish_id], record.true_portion,
                              record.true_toppings) != record.true_calories:
            raise ValueError(f"{path}: catalogue reference mismatch for {record.sample_id}.")
    return raw, [by_id[sample["sample_id"]] for sample in expected]


def sample_result(record: runner.BenchmarkSample, mode: str, catalogue: dict) -> dict:
    attempt = record.outcomes[mode]
    prediction = attempt.recognition
    dish_id = prediction.dish_id if prediction else None
    portion = prediction.portion if prediction else None
    toppings = prediction.topping_ids if prediction else []
    estimate = c.nominal_calories(catalogue[dish_id], portion, toppings) if (
        dish_id in catalogue and portion in c.PORTIONS
    ) else None
    dish_correct = dish_id == record.true_dish_id
    portion_correct = portion == record.true_portion
    toppings_correct = set(toppings) == set(record.true_toppings)
    if attempt.status == "needs_retake":
        error_group = "retake"
    elif prediction is None:
        error_group = "no_response"
    elif dish_id not in catalogue:
        error_group = "unsupported"
    elif not dish_correct:
        error_group = "wrong_dish"
    elif not portion_correct and not toppings_correct:
        error_group = "wrong_both"
    elif not portion_correct:
        error_group = "wrong_portion"
    elif not toppings_correct:
        error_group = "wrong_toppings"
    else:
        error_group = "full_match"
    error = estimate - record.true_calories if estimate is not None else None
    return {
        "status": attempt.status, "dish_id": dish_id, "dish_name": (
            prediction.unsupported_dish_name if prediction else None
        ), "portion": portion, "toppings": toppings, "dish_correct": dish_correct,
        "portion_correct": portion_correct, "error_group": error_group,
        "estimated_calories": estimate, "signed_error_kcal": error,
        "signed_error_percent": error / record.true_calories * 100 if error is not None else None,
        "reason": attempt.telemetry.reason, "jev_dish_id": attempt.telemetry.jev_dish_id,
        "jev_score": attempt.telemetry.jev_dish_score, "provider_used": attempt.telemetry.provider_used,
        "vlm_fallback": attempt.telemetry.vlm_fallback, "latency_ms": attempt.telemetry.latency_ms,
        "cost_usd": attempt.cost_usd, "known_cost_usd": attempt.known_cost_usd,
        "alternatives": [alternative.dish_id for alternative in prediction.alternatives] if prediction else [],
    }


def nutrition_metrics(rows: list[dict]) -> dict:
    errors = [row["signed_error_kcal"] for row in rows if row["signed_error_kcal"] is not None]
    pct = [row["signed_error_percent"] for row in rows if row["signed_error_percent"] is not None]
    return {
        "n": len(rows), "estimates": len(errors), "mae_kcal": c.mean([abs(e) for e in errors]),
        "mape_percent": c.mean([abs(e) for e in pct]), "mean_signed_error_kcal": c.mean(errors),
        "mean_signed_error_percent": c.mean(pct), "median_absolute_error_kcal": c.percentile([abs(e) for e in errors], 50),
        "under": sum(e < 0 for e in errors), "over": sum(e > 0 for e in errors),
        "exact": sum(e == 0 for e in errors),
    }


def mode_metrics(records: list[runner.BenchmarkSample], rows: list[dict], mode: str, catalogue: dict) -> dict:
    predicted = [row["outcomes"][mode] for row in rows]
    summary = runner._summarize(records, mode, catalogue)
    portion_confusion = {
        true: {guess: sum(row["true_portion"] == true and (outcome["portion"] or "missing") == guess
                          for row, outcome in zip(rows, predicted, strict=True))
               for guess in PORTION_LABELS}
        for true in c.PORTIONS
    }
    portion_by_label = {}
    for portion in c.PORTIONS:
        correct = portion_confusion[portion][portion]
        actual = sum(portion_confusion[portion].values())
        guesses = sum(cells[portion] for cells in portion_confusion.values())
        portion_by_label[portion] = {
            "actual": actual, "predicted": guesses, "correct": correct,
            "precision": correct / guesses if guesses else None,
            "recall": correct / actual if actual else None,
        }
    tp = fp = fn = 0
    for row, outcome in zip(rows, predicted, strict=True):
        true, guessed = set(row["true_toppings"]), set(outcome["toppings"])
        tp += len(true & guessed)
        fp += len(guessed - true)
        fn += len(true - guessed)
    accepted = [outcome for outcome in predicted if outcome["reason"] == "jev_confident"]
    wrong = [row["sample_id"] for row in rows if row["outcomes"][mode]["reason"] == "jev_confident"
             and not row["outcomes"][mode]["dish_correct"]]
    handoffs = [row for row in rows if row["outcomes"][mode]["reason"] in (
        "jev_low_score", "jev_other", "jev_photo_error", "jev_details_error",
    ) and row["outcomes"][mode]["jev_dish_id"] is not None]
    initial_correct = [row for row in handoffs if row["outcomes"][mode]["jev_dish_id"] == row["true_dish_id"]]
    stages = [stage for record in records for stage in record.outcomes[mode].telemetry.stages]
    stage_latency = {}
    for name in ("jev_photo", "jev_details", "vlm"):
        latencies = [stage.latency_ms for stage in stages if stage.name == name]
        if latencies:
            stage_latency[name] = {"n": len(latencies), "p50_ms": c.percentile(latencies, 50),
                                   "p95_ms": c.percentile(latencies, 95)}
    by_type = {}
    for dish_type in TYPES:
        group = [row["outcomes"][mode] for row in rows if row["dish_type"] == dish_type]
        by_type[dish_type] = {**nutrition_metrics(group), "dish_correct": sum(r["dish_correct"] for r in group)}
    return {
        **summary, "dish_correct": sum(row["dish_correct"] for row in predicted),
        "portion_correct": sum(row["portion_correct"] for row in predicted),
        "portion_confusion": portion_confusion, "portion_by_label": portion_by_label,
        "topping_counts": {"tp": tp, "fp": fp, "fn": fn}, "nutrition": nutrition_metrics(predicted),
        "nutrition_by_type": by_type, "status_counts": dict(Counter(r["status"] for r in predicted)),
        "error_groups": {name: sum(r["error_group"] == name for r in predicted) for name in ERROR_GROUPS},
        "route_counts": dict(Counter(r["reason"] for r in predicted)),
        "accepted_jev": len(accepted), "confident_wrong_ids": wrong,
        "wrong_among_accepted_jev": len(wrong) / len(accepted) if accepted else None,
        "handoff_with_jev_dish": len(handoffs), "handoff_initial_correct": len(initial_correct),
        "handoff_final_correct": sum(r["outcomes"][mode]["dish_correct"] for r in handoffs),
        "handoff_correct_to_wrong": [r["sample_id"] for r in initial_correct if not r["outcomes"][mode]["dish_correct"]],
        "handoff_wrong_to_correct": [r["sample_id"] for r in handoffs if r["outcomes"][mode]["dish_correct"]
                                     and r["outcomes"][mode]["jev_dish_id"] != r["true_dish_id"]],
        "known_cost_per_scan_lower_bound_usd": summary["known_cost_total_usd"] / len(rows),
        "fallback_scans": sum(r["vlm_fallback"] for r in predicted),
        "provider_counts": dict(Counter(r["provider_used"] for r in predicted if r["provider_used"])),
        "stage_latency": stage_latency,
    }


def paired_metrics(rows: list[dict]) -> dict:
    pairs = [tuple(row["outcomes"][mode] for mode in MODES) for row in rows]
    joint = [pair for pair in pairs if all(outcome["estimated_calories"] is not None for outcome in pair)]
    return {
        "both_correct": sum(a["dish_correct"] and b["dish_correct"] for a, b in pairs),
        "jev_only_correct": sum(a["dish_correct"] and not b["dish_correct"] for a, b in pairs),
        "vlm_only_correct": sum(not a["dish_correct"] and b["dish_correct"] for a, b in pairs),
        "neither_correct": sum(not a["dish_correct"] and not b["dish_correct"] for a, b in pairs),
        "shared_estimates": len(joint),
        "shared_nutrition": {mode: nutrition_metrics([pair[i] for pair in joint]) for i, mode in enumerate(MODES)},
    }


def analyze_run(path: Path, *, balanced: bool, catalogue: dict) -> dict:
    raw, records = load_run(path, balanced=balanced, catalogue=catalogue)
    rows = [{
        "sample_id": r.sample_id, "true_dish_id": r.true_dish_id, "true_portion": r.true_portion,
        "true_toppings": r.true_toppings, "true_calories": r.true_calories, "dish_type": r.dish_type,
        "view_angle": r.view_angle, "image_preparation_ms": r.image_preparation_ms,
        "outcomes": {mode: sample_result(r, mode, catalogue) for mode in MODES},
    } for r in records]
    baseline = sum(r.true_portion == ("standard" if r.view_angle == "45_degree" else "large") for r in records)
    source = path.resolve().relative_to(ROOT_DIR).as_posix() if path.resolve().is_relative_to(ROOT_DIR) else str(path)
    return {
        "source": source, "created_at": raw["created_at"], "selection": raw["selection"],
        "benchmark_version": raw["benchmark_version"], "config": raw["config"], "prices": raw["prices"],
        "n": len(rows), "angle_baseline_correct": baseline, "angle_baseline_balanced": 1 / 3,
        "image_preparation_ms": {"p50": c.percentile([r.image_preparation_ms for r in records], 50),
                                 "p95": c.percentile([r.image_preparation_ms for r in records], 95)},
        "modes": {mode: mode_metrics(records, rows, mode, catalogue) for mode in MODES},
        "paired": paired_metrics(rows), "samples": rows,
    }


def grouped_bars(ax, labels, values, *, ylabel: str, fmt: str = "%.1f", annotations=None, horizontal=False):
    width = 0.35
    for index, mode in enumerate(MODES):
        positions = [i + (index - 0.5) * width for i in range(len(labels))]
        bar = ax.barh if horizontal else ax.bar
        container = bar(positions, values[mode], width, color=COLORS[mode], label=MODE_LABELS[mode])
        ax.bar_label(container, labels=annotations[mode] if annotations else None, fmt=fmt, padding=3, fontsize=9)
    if horizontal:
        ax.set_yticks(range(len(labels)), labels)
        ax.set_xlabel(ylabel)
        ax.invert_yaxis()
    else:
        ax.set_xticks(range(len(labels)), labels)
        ax.set_ylabel(ylabel)
    ax.legend(frameon=False, loc="best")


def save_figure(fig, name: str, out_dir: Path, report_assets: Path) -> None:
    fig.savefig(out_dir / f"{name}.png", dpi=180, facecolor="white")
    fig.savefig(report_assets / f"{name}.pdf", facecolor="white")
    plt.close(fig)


def render_charts(run: dict, out_dir: Path, report_assets: Path) -> None:
    """Publish figures for the full test split; all values come from the scored run."""
    out_dir.mkdir(parents=True, exist_ok=True)
    report_assets.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "axes.spines.top": False,
                         "axes.spines.right": False, "axes.titleweight": "bold", "axes.axisbelow": True,
                         "axes.grid": True, "grid.alpha": 0.18, "pdf.fonttype": 42})
    metrics = run["modes"]

    fig, ax = plt.subplots(figsize=(9, 4.1), layout="constrained")
    keys = ("dish_accuracy", "portion_accuracy", "portion_accuracy_angle_portion_balanced",
            "topping_precision", "topping_recall")
    values = {mode: [100 * (metrics[mode][key] or 0) for key in keys] for mode in MODES}
    annotations = {mode: [f"{value:.1f}" if metrics[mode][key] is not None else "N/A"
                          for key, value in zip(keys, values[mode], strict=True)] for mode in MODES}
    grouped_bars(ax, ["Đúng món", "Đúng\nkhẩu phần", "Khẩu phần\ncân bằng", "Phần thêm\nprecision", "Phần thêm\nrecall"],
                 values, ylabel="Tỷ lệ (%)", annotations=annotations)
    ax.set_ylim(0, 100)
    ax.set_title("Chất lượng nhận dạng trên 30 ảnh giữ riêng")
    save_figure(fig, "01_recognition", out_dir, report_assets)

    fig, axes = plt.subplots(1, 2, figsize=(9, 4), layout="constrained", sharey=True)
    for mode, ax in zip(MODES, axes, strict=True):
        confusion = metrics[mode]["portion_confusion"]
        matrix = [[confusion[truth][guess] for guess in PORTION_LABELS] for truth in c.PORTIONS]
        ax.imshow(matrix, cmap="Blues", vmin=0, vmax=max(1, max(sum(r) for r in matrix)))
        for i, row in enumerate(matrix):
            for j, count in enumerate(row):
                ax.text(j, i, str(count), ha="center", va="center", color="white" if count > 7 else "#18354A")
        ax.set_xticks(range(4), PORTION_LABELS.values())
        ax.set_yticks(range(3), [PORTION_LABELS[p] for p in c.PORTIONS])
        ax.set_title(MODE_LABELS[mode])
        ax.set_xlabel("Khẩu phần dự đoán")
        ax.grid(False)
    axes[0].set_ylabel("Khẩu phần tham chiếu")
    fig.suptitle("Ma trận nhầm lẫn khẩu phần (số ảnh)", fontweight="bold")
    save_figure(fig, "02_portion_confusion", out_dir, report_assets)

    fig, axes = plt.subplots(1, 2, figsize=(10, 4.4), layout="constrained")
    for ax, key, label in zip(axes, ("mae_kcal", "mape_percent"), ("MAE (kcal)", "MAPE (%)"), strict=True):
        values = {mode: [metrics[mode]["nutrition_by_type"][kind][key] or 0 for kind in TYPES] for mode in MODES}
        annotations = {mode: [] for mode in MODES}
        for mode in MODES:
            for kind in TYPES:
                group = metrics[mode]["nutrition_by_type"][kind]
                value = f"{group[key]:.1f}" if group[key] is not None else "N/A"
                annotations[mode].append(f"{value}\n({group['estimates']}/{group['n']})")
        grouped_bars(ax, list(TYPES.values()), values, ylabel=label, annotations=annotations)
        ax.set_ylim(0, max(30 if key == "mape_percent" else 1, max(max(v) for v in values.values()) * 1.38))
    for position, target in ((0, 15), (1, 25)):
        axes[1].hlines(target, position - 0.4, position + 0.4, color="#7A4040", linestyle="--", linewidth=1.5)
    axes[1].set_title("Nét đứt: mục tiêu MAPE theo nhóm", fontsize=10)
    fig.suptitle("Sai số calo theo loại món và số ảnh có ước lượng", fontweight="bold")
    save_figure(fig, "03_calorie_by_type", out_dir, report_assets)

    fig, axes = plt.subplots(1, 3, figsize=(11, 4.2), layout="constrained")
    grouped_bars(axes[0], ["P50", "P95"], {mode: [metrics[mode]["latency_ms"][p] / 1000 for p in ("p50", "p95")]
                                             for mode in MODES}, ylabel="Giây", fmt="%.2f")
    axes[0].set_title("Độ trễ nhận dạng")
    axes[0].set_ylim(0, max(30, max(metrics[m]["latency_ms"]["p95"] for m in MODES) / 1000 * 1.2))
    grouped_bars(axes[1], ["Dùng VLM", "Chụp lại"], {mode: [round(metrics[mode]["vlm_usage_rate"] * run["n"]),
                                                              metrics[mode]["retakes"]] for mode in MODES},
                 ylabel="Số ảnh", fmt="%d")
    axes[1].set_ylim(0, run["n"] * 1.2)
    axes[1].set_title("Định tuyến")
    cost = [metrics[mode]["known_cost_per_scan_lower_bound_usd"] * 1000 for mode in MODES]
    bars = axes[2].bar([MODE_LABELS[m] for m in MODES], cost, color=[COLORS[m] for m in MODES], width=0.65)
    labels = [("≥" if metrics[mode]["cost_per_scan_mean_usd"] is None else "") + f"{value:.3f}"
              for mode, value in zip(MODES, cost, strict=True)]
    axes[2].bar_label(bars, labels=labels, padding=4)
    axes[2].axhline(0.8, color="#7A4040", linestyle="--", label="Mục tiêu")
    axes[2].legend(frameon=False, loc="upper left", fontsize=9)
    axes[2].set_ylabel("USD / 1.000 lượt")
    axes[2].set_ylim(0, max(1, max(cost) * 1.45))
    axes[2].set_title("Chi phí ghi nhận")
    save_figure(fig, "04_latency_routing_cost", out_dir, report_assets)

    fig, axes = plt.subplots(1, 2, figsize=(11, 4.8), layout="constrained")
    values = {mode: [r["outcomes"][mode]["signed_error_percent"] for r in run["samples"]
                     if r["outcomes"][mode]["signed_error_percent"] is not None] for mode in MODES}
    combined = [v for data in values.values() for v in data]
    low = min(0, math.floor(min(combined, default=0) / 10) * 10)
    high = max(10, math.ceil(max(combined, default=0) / 10) * 10)
    for mode in MODES:
        axes[0].hist(values[mode], bins=list(range(low, high + 10, 10)), alpha=0.58, color=COLORS[mode],
                     label=f"{MODE_LABELS[mode]} (n={len(values[mode])})")
    axes[0].axvline(0, color="#333333", linewidth=1)
    axes[0].set_xlabel("Sai số calo có dấu (%)")
    axes[0].set_ylabel("Số ảnh")
    axes[0].set_title("Phân bố sai số năng lượng")
    axes[0].legend(frameon=False, fontsize=9)
    grouped_bars(axes[1], list(ERROR_GROUPS.values()),
                 {mode: [metrics[mode]["error_groups"][group] for group in ERROR_GROUPS] for mode in MODES},
                 ylabel="Số ảnh", fmt="%d", horizontal=True)
    axes[1].set_xlim(0, max(max(m["error_groups"].values()) for m in metrics.values()) * 1.3)
    axes[1].set_title("Nhóm lỗi đầu tiên")
    save_figure(fig, "05_error_distribution", out_dir, report_assets)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", type=Path, default=runner.DEFAULT_OUT)
    parser.add_argument("--balanced", type=Path, default=runner.BALANCED_OUT)
    parser.add_argument("--out-dir", type=Path, default=ROOT_DIR / "evaluation" / "charts")
    parser.add_argument("--report-assets", type=Path, default=ROOT_DIR / "docs" / "report" / "assets" / "charts")
    args = parser.parse_args(argv)
    catalogue = load_catalogue()
    full = analyze_run(args.full, balanced=False, catalogue=catalogue)
    balanced = analyze_run(args.balanced, balanced=True, catalogue=catalogue)
    render_charts(full, args.out_dir, args.report_assets)
    c.write_json(args.out_dir / "metrics.json", {"task": "TASK-4.2", "full_test": full, "balanced_subset": balanced})
    print(f"Scored {full['n']} full test and {balanced['n']} diagnostic photos offline; wrote {args.out_dir}.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
