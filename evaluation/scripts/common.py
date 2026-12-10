"""Shared helpers for the evaluation scripts (ADR 0008).

Dataset and split loading, catalogue lookups, image preparation within Jev's limits, the
resolver's calorie formula (until TASK-2.2), metrics, cost, and the billed-call confirmation.
No function here calls a paid API.
"""

from __future__ import annotations

import io
import json
import logging
import math
import os
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Iterable, Optional

from PIL import Image, ImageEnhance, ImageFilter, ImageOps

from backend.app.core.config import ROOT_DIR, settings

DATASET_DIR = ROOT_DIR / "evaluation" / "dataset"
IMAGES_DIR = DATASET_DIR / "images"
GROUND_TRUTH_FILE = DATASET_DIR / "ground_truth.json"
SPLITS_FILE = DATASET_DIR / "splits.json"
EXTRAS_DIR = DATASET_DIR / "extras"
EXTRAS_LABELS_FILE = EXTRAS_DIR / "labels.json"
RESULTS_DIR = ROOT_DIR / "evaluation" / "results"
PRICES_FILE = ROOT_DIR / "evaluation" / "model_prices.json"

# Jev image limits (docs.typesafe.ai/go/images): PNG/JPEG only, rejected (not resized) otherwise.
JEV_MIN_SIDE = 280
JEV_MAX_SIDE = 1568
JEV_MAX_PIXELS = 2_458_624
JEV_MAX_BYTES = 16 * 1024 * 1024
RESIZE_JPEG_QUALITY = 90

# Rough token counts per call, used ONLY for the cost estimate printed before a billed run.
# Real costs come from the usage the APIs report.
ESTIMATED_TOKENS: dict[str, tuple[int, int]] = {
    "vlm": (5_000, 400),
    "jev_call1": (6_000, 50),
    "jev_call2": (4_500, 20),
}

PORTIONS = ("small", "standard", "large")


# ==============================================================================
# Dataset, split, catalogue
# ==============================================================================


def _read_json(path: Path) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_ground_truth() -> dict[str, dict]:
    """All benchmark samples keyed by sample_id."""
    return {s["sample_id"]: s for s in _read_json(GROUND_TRUTH_FILE)["samples"]}


def load_split(name: str) -> list[dict]:
    """Samples of one split ('tune' or 'test'), in the split file's order."""
    splits = _read_json(SPLITS_FILE)
    if name not in ("tune", "test"):
        raise ValueError(f"Unknown split '{name}'")
    samples = load_ground_truth()
    return [samples[sid] for sid in splits[name]]


def load_catalogue(path: Optional[Path] = None) -> dict[str, dict]:
    """Catalogue dishes keyed by dish_id (nutrition_ref.json)."""
    data = _read_json(path or settings.NUTRITION_REF_PATH)
    return {d["dish_id"]: d for d in data["dishes"]}


def sample_image_bytes(sample: dict) -> bytes:
    return (IMAGES_DIR / sample["image_name"]).read_bytes()


def valid_toppings(dish_id: Optional[str], topping_ids: Iterable[str], catalogue: dict) -> list[str]:
    """Keep only topping_ids that belong to the dish (order kept, duplicates removed)."""
    if not dish_id or dish_id not in catalogue:
        return []
    allowed = {t["topping_id"] for t in catalogue[dish_id]["toppings"]}
    out: list[str] = []
    for t in topping_ids:
        if t in allowed and t not in out:
            out.append(t)
    return out


def nominal_calories(dish: dict, portion: str, topping_ids: Iterable[str]) -> int:
    """Resolver formula (docs/specs/nutrition-resolver.md): base x coef + toppings (not scaled).

    Temporary copy for evaluation until TASK-2.2 provides nutrition_service.py.
    """
    coef = dish["portion_coefficients"][portion]
    extra = {t["topping_id"]: t["additional_calories"] for t in dish["toppings"]}
    total = dish["base_portion"]["calories"] * coef + sum(extra[t] for t in topping_ids if t in extra)
    return int(math.floor(total + 0.5))


# ==============================================================================
# Images
# ==============================================================================


@dataclass
class PreparedImage:
    data: bytes
    mime_type: str
    width: int
    height: int
    resized: bool


def _within_jev_limits(fmt: Optional[str], width: int, height: int, size: int) -> bool:
    return (
        fmt in ("JPEG", "PNG")
        and min(width, height) >= JEV_MIN_SIDE
        and max(width, height) <= JEV_MAX_SIDE
        and width * height <= JEV_MAX_PIXELS
        and size <= JEV_MAX_BYTES
    )


def prepare_image(raw: bytes) -> PreparedImage:
    """Return the image unchanged if Jev accepts it; otherwise resize it into Jev's limits.

    The same bytes are sent to Jev and the VLM so the comparison is fair.
    Raises ValueError if the aspect ratio cannot fit (e.g. a 6:1 panorama).
    """
    with Image.open(io.BytesIO(raw)) as im:
        fmt = im.format
        width, height = im.size
        if _within_jev_limits(fmt, width, height, len(raw)):
            mime = "image/jpeg" if fmt == "JPEG" else "image/png"
            return PreparedImage(raw, mime, width, height, resized=False)

        img = ImageOps.exif_transpose(im).convert("RGB")
    w, h = img.size
    scale = min(1.0, JEV_MAX_SIDE / max(w, h), math.sqrt(JEV_MAX_PIXELS / (w * h)))
    if min(w, h) * scale < JEV_MIN_SIDE:
        scale = JEV_MIN_SIDE / min(w, h)
    new_w = min(JEV_MAX_SIDE, max(JEV_MIN_SIDE, round(w * scale)))
    new_h = min(JEV_MAX_SIDE, max(JEV_MIN_SIDE, round(h * scale)))
    if abs((new_w / new_h) - (w / h)) > 0.02 * (w / h) or new_w * new_h > JEV_MAX_PIXELS:
        raise ValueError(f"Image {w}x{h} cannot fit Jev's limits without distortion")
    resized = img.resize((new_w, new_h), Image.Resampling.LANCZOS)
    buf = io.BytesIO()
    resized.save(buf, format="JPEG", quality=RESIZE_JPEG_QUALITY)
    return PreparedImage(buf.getvalue(), "image/jpeg", new_w, new_h, resized=True)


def degrade_image(raw: bytes, kind: str) -> bytes:
    """Synthetic bad photo for the photo-check extras: 'blurry' or 'dark' (JPEG bytes)."""
    with Image.open(io.BytesIO(raw)) as im:
        img = ImageOps.exif_transpose(im).convert("RGB")
    if kind == "blurry":
        img = img.filter(ImageFilter.GaussianBlur(radius=max(img.size) / 50))
    elif kind == "dark":
        img = ImageEnhance.Brightness(img).enhance(0.08)
    else:
        raise ValueError(f"Unknown degradation '{kind}'")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=RESIZE_JPEG_QUALITY)
    return buf.getvalue()


@dataclass
class Extra:
    """A photo-check extra: an image Jev should flag (not food / blurry / dark / ...)."""

    extra_id: str
    expected: str
    raw: bytes
    source: str


def build_extras(base_samples: list[dict], n_blurry: int = 3, n_dark: int = 3) -> list[Extra]:
    """Synthetic blurry/dark copies of the first base samples + optional manual extras."""
    extras: list[Extra] = []
    for i, sample in enumerate(base_samples[: n_blurry + n_dark]):
        kind = "blurry" if i < n_blurry else "dark"
        extras.append(
            Extra(
                extra_id=f"EXTRA-{kind.upper()}-{sample['sample_id']}",
                expected=kind,
                raw=degrade_image(sample_image_bytes(sample), kind),
                source=f"synthetic {kind} copy of {sample['image_name']}",
            )
        )
    if EXTRAS_LABELS_FILE.exists():
        for item in _read_json(EXTRAS_LABELS_FILE):
            extras.append(
                Extra(
                    extra_id=f"EXTRA-FILE-{item['image_name']}",
                    expected=item["expected"],
                    raw=(EXTRAS_DIR / item["image_name"]).read_bytes(),
                    source=f"evaluation/dataset/extras/{item['image_name']}",
                )
            )
    return extras


# ==============================================================================
# Cost
# ==============================================================================


def load_prices(path: Path = PRICES_FILE) -> dict[str, dict]:
    if not path.exists():
        return {}
    return {k: v for k, v in _read_json(path).items() if not k.startswith("_")}


def cost_usd(
    model_key: Optional[str],
    input_tokens: Optional[int],
    output_tokens: Optional[int],
    prices: dict[str, dict],
) -> Optional[float]:
    """Cost of one call from token counts; None if the price or the counts are unknown."""
    price = prices.get(model_key or "")
    if price is None or input_tokens is None:
        return None
    out = output_tokens or 0
    return (input_tokens * price["input_per_1m"] + out * price["output_per_1m"]) / 1_000_000


def estimate_cost(model_key: str, kind: str, calls: int, prices: dict[str, dict]) -> Optional[float]:
    """Pre-run estimate for `calls` calls of a kind in ESTIMATED_TOKENS."""
    tokens_in, tokens_out = ESTIMATED_TOKENS[kind]
    one = cost_usd(model_key, tokens_in, tokens_out, prices)
    return None if one is None else one * calls


def sum_known(values: Iterable[Optional[float]]) -> Optional[float]:
    """Sum, or None if any part is unknown."""
    total = 0.0
    for v in values:
        if v is None:
            return None
        total += v
    return total


# ==============================================================================
# Metrics
# ==============================================================================


def percentile(values: list[float], p: float) -> Optional[float]:
    """Linear-interpolated percentile (p in 0-100); None for an empty list."""
    if not values:
        return None
    data = sorted(values)
    k = (len(data) - 1) * p / 100
    lo, hi = math.floor(k), math.ceil(k)
    if lo == hi:
        return data[lo]
    return data[lo] + (data[hi] - data[lo]) * (k - lo)


def mean(values: list[float]) -> Optional[float]:
    return sum(values) / len(values) if values else None


@dataclass
class Prediction:
    """What a recognizer said about one image, in catalogue terms."""

    dish_id: Optional[str]
    portion: Optional[str]
    toppings: list[str] = field(default_factory=list)


def score_predictions(
    samples: list[dict], predictions: list[Optional[Prediction]], catalogue: dict
) -> dict:
    """Accuracy, topping precision/recall and calorie error for aligned samples/predictions.

    A None prediction (call failed) counts as wrong. A dish not in the catalogue gets no calorie
    estimate ("no_estimate").
    """
    n = len(samples)
    dish_ok = portion_ok = tp = fp = fn = 0
    abs_err: list[float] = []
    pct_err: list[float] = []
    by_type: dict[str, list[float]] = {}
    no_estimate = 0
    for sample, pred in zip(samples, predictions):
        true_tops = set(sample["true_toppings"])
        if pred is None:
            fn += len(true_tops)
            no_estimate += 1
            continue
        dish_ok += pred.dish_id == sample["true_dish_id"]
        portion_ok += pred.portion == sample["true_portion"]
        pred_tops = set(pred.toppings)
        tp += len(pred_tops & true_tops)
        fp += len(pred_tops - true_tops)
        fn += len(true_tops - pred_tops)
        if pred.dish_id in catalogue and pred.portion in PORTIONS:
            est = nominal_calories(catalogue[pred.dish_id], pred.portion, pred.toppings)
            err = abs(est - sample["true_calories"])
            abs_err.append(err)
            pct = err / sample["true_calories"] * 100
            pct_err.append(pct)
            by_type.setdefault(sample["dish_type"], []).append(pct)
        else:
            no_estimate += 1
    return {
        "n": n,
        "dish_accuracy": dish_ok / n if n else None,
        "portion_accuracy": portion_ok / n if n else None,
        "topping_precision": tp / (tp + fp) if (tp + fp) else None,
        "topping_recall": tp / (tp + fn) if (tp + fn) else None,
        "calorie_mae": mean(abs_err),
        "calorie_mape": mean(pct_err),
        "calorie_mape_by_type": {k: mean(v) for k, v in sorted(by_type.items())},
        "no_estimate": no_estimate,
    }


# ==============================================================================
# Output, confirmation, logging
# ==============================================================================


def write_json(path: Path, data: Any) -> None:
    """Write JSON (UTF-8, Vietnamese kept) via a temp file so a crash never leaves half a file."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
        f.write("\n")
    os.replace(tmp, path)


def read_json(path: Path) -> Any:
    return _read_json(path)


def confirm_billed(assume_yes: bool) -> bool:
    """Ask before billed calls. --yes skips the question; a non-interactive shell needs --yes."""
    if assume_yes:
        return True
    if not sys.stdin or not sys.stdin.isatty():
        print("Not an interactive terminal: re-run with --yes to make the billed calls.")
        return False
    answer = input("Make these billed API calls? [y/N] ")
    return answer.strip().lower() in ("y", "yes")


def setup_logging(verbose: bool) -> None:
    logging.basicConfig(
        level=logging.INFO if verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )


def fmt_pct(x: Optional[float]) -> str:
    return "—" if x is None else f"{x * 100:.1f}%"


def fmt_num(x: Optional[float], digits: int = 0, suffix: str = "") -> str:
    return "—" if x is None else f"{x:.{digits}f}{suffix}"


def fmt_usd(x: Optional[float]) -> str:
    return "unknown" if x is None else f"${x:.6f}"


def short_error(exc: BaseException, limit: int = 300) -> str:
    text = f"{type(exc).__name__}: {exc}"
    return text if len(text) <= limit else text[: limit - 3] + "..."
