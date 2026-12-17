"""Offline tests for the evaluation scripts (TASK-1.4 / TASK-1.5, ADR 0008).

No network: Jev and the VLM are replaced by fakes. Covers image preparation within Jev's
limits, the calorie formula against the ground truth, Jev question building and answer parsing,
the Jev-first simulation and threshold suggestions, cost, and full script runs with fakes.
"""

from __future__ import annotations

import io
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

import pytest
from PIL import Image as PILImage
from typesafe_sdk import ChoiceAnswer, Choice, NoulAnswer, Noul, Usage

from backend.app.core.config import settings
from backend.app.data.catalogue import load_catalogue
from backend.app.models.schemas import DishTypeEnum, PortionSizeEnum, VLMMealAnalysis
from backend.app.services import jev_service as jq
from backend.app.services.vlm_engine import BaseVLMProvider, TokenUsage, VLMEngine
from evaluation.scripts import check_jev
from evaluation.scripts import common as c
from evaluation.scripts import compare_jev_vs_vlm as cmp
from evaluation.scripts import test_vlm_standalone as vs


@pytest.fixture(scope="module")
def catalogue() -> dict:
    return load_catalogue()


def _jpeg(width: int, height: int, fmt: str = "JPEG") -> bytes:
    buf = io.BytesIO()
    PILImage.new("RGB", (width, height), (200, 120, 40)).save(buf, format=fmt)
    return buf.getvalue()


def _within_limits(data: bytes) -> bool:
    with PILImage.open(io.BytesIO(data)) as im:
        w, h = im.size
        return (
            im.format in ("JPEG", "PNG")
            and c.JEV_MIN_SIDE <= min(w, h)
            and max(w, h) <= c.JEV_MAX_SIDE
            and w * h <= c.JEV_MAX_PIXELS
        )


# ==============================================================================
# Image preparation
# ==============================================================================


class TestPrepareImage:
    def test_valid_image_sent_unchanged(self):
        raw = _jpeg(800, 600)
        out = c.prepare_image(raw)
        assert out.data == raw and not out.resized and out.mime_type == "image/jpeg"

    def test_small_image_upscaled_to_min_side(self):
        out = c.prepare_image(_jpeg(480, 270))
        assert out.resized and min(out.width, out.height) >= c.JEV_MIN_SIDE
        assert _within_limits(out.data)

    def test_large_image_downscaled(self):
        out = c.prepare_image(_jpeg(2000, 1500))
        assert out.resized and max(out.width, out.height) <= c.JEV_MAX_SIDE
        assert _within_limits(out.data)

    def test_webp_converted_to_jpeg(self):
        out = c.prepare_image(_jpeg(600, 600, fmt="WEBP"))
        assert out.resized and out.mime_type == "image/jpeg" and _within_limits(out.data)

    def test_extreme_aspect_ratio_rejected(self):
        with pytest.raises(ValueError):
            c.prepare_image(_jpeg(3000, 200))

    def test_every_benchmark_image_fits_jev_limits(self):
        for sample in c.load_ground_truth().values():
            assert _within_limits(c.prepare_image(c.sample_image_bytes(sample)).data), sample["image_name"]

    def test_degraded_extras_are_valid_images(self):
        raw = _jpeg(800, 600)
        for kind in ("blurry", "dark"):
            assert _within_limits(c.prepare_image(c.degrade_image(raw, kind)).data)


# ==============================================================================
# Calories, metrics, cost
# ==============================================================================


def test_nominal_calories_reproduces_ground_truth(catalogue):
    for s in c.load_ground_truth().values():
        dish = catalogue[s["true_dish_id"]]
        assert c.nominal_calories(dish, s["true_portion"], s["true_toppings"]) == s["true_calories"], s["sample_id"]


def test_valid_toppings_filters_to_dish(catalogue):
    assert c.valid_toppings("com_tam_suon", ["them_bi", "nope", "them_bi"], catalogue) == ["them_bi"]
    assert c.valid_toppings("not_a_dish", ["them_bi"], catalogue) == []


def test_score_predictions(catalogue):
    samples = [s for s in c.load_split("tune")[:3]]
    preds = [
        c.Prediction(samples[0]["true_dish_id"], samples[0]["true_portion"], list(samples[0]["true_toppings"])),
        c.Prediction("pho_bo_tai", "standard", []),
        None,
    ]
    scores = c.score_predictions(samples, preds, catalogue)
    assert scores["n"] == 3
    assert scores["dish_accuracy"] == pytest.approx(1 / 3)
    assert scores["no_estimate"] == 1  # the failed call
    assert scores["calorie_mape"] is not None


def test_cost_usd():
    prices = {"openai:gpt-6-luna": {"input_per_1m": 0.10, "output_per_1m": 0.50}}
    assert c.cost_usd("openai:gpt-6-luna", 1_000_000, 1_000_000, prices) == pytest.approx(0.60)
    assert c.cost_usd("unknown:model", 100, 10, prices) is None
    assert c.cost_usd("openai:gpt-6-luna", None, 10, prices) is None
    assert c.sum_known([0.1, None]) is None and c.sum_known([0.1, 0.2]) == pytest.approx(0.3)


def test_percentile():
    assert c.percentile([], 50) is None
    assert c.percentile([1, 2, 3, 4], 50) == pytest.approx(2.5)
    assert c.percentile([10], 95) == 10


# ==============================================================================
# Jev questions and answers
# ==============================================================================


def _choice(label: str, probs: dict[str, float]) -> ChoiceAnswer:
    return ChoiceAnswer(choice=label, confidence=probs[label], probabilities=probs)


def _call1_response(dish: str, confidence: float, catalogue: dict, usable: float = 0.9,
                    is_food: float = 0.97) -> SimpleNamespace:
    others = [d for d in catalogue if d != dish]
    rest = (1 - confidence) / 3
    probs = {dish: confidence, others[0]: rest, others[1]: rest, jq.OTHER_DISH: rest}
    quality = {"usable": usable, "blurry": (1 - usable) / 3, "dark": (1 - usable) / 3,
               "multiple_dishes": (1 - usable) / 3}
    top_quality = max(quality, key=quality.get)
    return SimpleNamespace(
        nouls={"is_food": NoulAnswer(noul=is_food)},
        choices={"photo_quality": _choice(top_quality, quality), "dish": _choice(dish, probs)},
        usage=Usage(input_tokens=6000, output_tokens=12),
        model=settings.JEV_MODEL,
    )


def _call2_response(dish: dict, portion: str = "standard", present: Optional[set] = None) -> SimpleNamespace:
    present = present or set()
    probs = {"small": 0.1, "standard": 0.1, "large": 0.1}
    probs[portion] = 0.8
    nouls = {f"{jq.TOPPING_PREFIX}{t['topping_id']}": NoulAnswer(noul=0.9 if t["topping_id"] in present else 0.1)
             for t in dish["toppings"]}
    return SimpleNamespace(nouls=nouls, choices={"portion": _choice(portion, probs)},
                           usage=Usage(input_tokens=4500, output_tokens=8), model=settings.JEV_MODEL)


class TestJevQuestions:
    def test_call1_options_come_from_catalogue(self, catalogue):
        q = jq.build_photo_and_dish_questions(catalogue)
        assert isinstance(q["is_food"], Noul)
        assert isinstance(q["dish"], Choice) and isinstance(q["photo_quality"], Choice)
        assert set(q["dish"].criteria) == set(catalogue) | {jq.OTHER_DISH}
        assert set(q["photo_quality"].criteria) == set(jq.QUALITY_CRITERIA)
        assert "`photo`" in q["dish"].instructions

    def test_call2_has_one_question_per_topping(self, catalogue):
        for dish in catalogue.values():
            q = jq.build_portion_and_toppings_questions(dish)
            assert set(q["portion"].criteria) == {"small", "standard", "large"}
            tops = {k.removeprefix(jq.TOPPING_PREFIX) for k in q if k.startswith(jq.TOPPING_PREFIX)}
            assert tops == {t["topping_id"] for t in dish["toppings"]}

    def test_parse_call1(self, catalogue):
        parsed = jq.parse_photo_and_dish(_call1_response("pho_bo_tai", 0.8, catalogue), catalogue)
        assert parsed["dish"] == "pho_bo_tai" and parsed["dish_confidence"] == pytest.approx(0.8)
        assert parsed["photo_quality"] == "usable" and parsed["usable_prob"] == pytest.approx(0.9)
        assert jq.OTHER_DISH not in parsed["alternatives"] and "pho_bo_tai" not in parsed["alternatives"]
        assert len(parsed["alternatives"]) == 2

    def test_parse_call1_rejects_unknown_dish(self, catalogue):
        response = _call1_response("pho_bo_tai", 0.8, catalogue)
        bad = dict(response.choices)
        bad["dish"] = ChoiceAnswer(choice="pizza", confidence=0.9, probabilities={"pizza": 0.9})
        with pytest.raises(jq.JevAnswerError):
            jq.parse_photo_and_dish(SimpleNamespace(nouls=response.nouls, choices=bad), catalogue)

    def test_parse_call2(self, catalogue):
        dish = catalogue["com_tam_suon"]
        parsed = jq.parse_portion_and_toppings(_call2_response(dish, "large", {"them_bi"}), dish)
        assert parsed["portion"] == "large" and parsed["toppings"] == ["them_bi"]

    def test_parse_call2_missing_topping_answer(self, catalogue):
        dish = catalogue["com_tam_suon"]
        response = _call2_response(dish)
        response.nouls.pop(f"{jq.TOPPING_PREFIX}them_bi")
        with pytest.raises(jq.JevAnswerError):
            jq.parse_portion_and_toppings(response, dish)

    @pytest.mark.asyncio
    async def test_client_sends_image_in_state_with_header(self, catalogue):
        sdk = _FakeSDK(lambda q, data: _call1_response("pho_bo_tai", 0.8, catalogue))
        client = jq.JevClient("key", "jev-latest", 5.0, client=sdk)
        _, latency = await client.ask(b"jpeg-bytes", jq.build_photo_and_dish_questions(catalogue))
        kwargs = sdk.calls[0]
        assert kwargs["extra_headers"] == jq.IMAGE_HEADER
        assert kwargs["model"] == "jev-latest"
        assert bytes(kwargs["state"][jq.STATE_KEY].data) == b"jpeg-bytes"
        assert latency >= 0


class _FakeSDK:
    """Stands in for typesafe_sdk.AsyncTypeSafeClient (no network)."""

    def __init__(self, answer, models: Optional[list[str]] = None):
        self._answer = answer
        self.calls: list[dict] = []
        names = models if models is not None else [settings.JEV_MODEL]
        self.models = SimpleNamespace(list=self._list, names=names)
        self.closed = False

    async def _list(self):
        return SimpleNamespace(models=[SimpleNamespace(name=n) for n in self.models.names])

    async def system_one(self, **kwargs):
        self.calls.append(kwargs)
        return self._answer(kwargs["questions"], bytes(kwargs["state"][jq.STATE_KEY].data))

    async def aclose(self):
        self.closed = True


@pytest.mark.parametrize(("args", "expected_calls"), [(["--dry-run"], 0), (["--yes"], 1)])
def test_check_jev_request_count(monkeypatch, capsys, catalogue, args, expected_calls):
    sample = c.load_split("tune")[0]
    dish_id = sample["true_dish_id"]
    sdk = _FakeSDK(lambda questions, data: _call1_response(dish_id, 0.8, catalogue))
    sdk.models.list = None

    def make_sdk(**kwargs):
        assert kwargs["model"] == settings.JEV_MODEL
        assert kwargs["retry"].max_retries == 0
        return sdk

    monkeypatch.setattr(settings, "TYPESAFE_API_KEY", "fake-key")
    monkeypatch.setattr(jq, "AsyncTypeSafeClient", make_sdk)

    assert check_jev.main(args) == 0
    assert len(sdk.calls) == expected_calls
    output = capsys.readouterr().out
    if expected_calls:
        assert set(sdk.calls[0]["questions"]) == {"dish", "is_food", "photo_quality"}
        assert sdk.closed
        assert "Jev OK" in output
        assert f"Predicted {dish_id} | expected {dish_id}" in output
    else:
        assert "No API calls made" in output


# ==============================================================================
# Jev-first simulation and suggestions
# ==============================================================================


def _record(true_dish: str, jev_dish: str, conf: float, vlm_dish: str = "pho_bo_tai",
            call1_ok: bool = True, call2_ok: bool = True) -> dict:
    sample = next(s for s in c.load_ground_truth().values() if s["true_dish_id"] == true_dish)
    call1 = ({"ok": True, "dish": jev_dish, "dish_confidence": conf, "alternatives": [], "is_food": 0.95,
              "usable_prob": 0.9, "latency_ms": 100.0, "cost_usd": 0.0002}
             if call1_ok else {"ok": False, "error": "boom", "latency_ms": 50.0})
    call2 = None
    if call1_ok and jev_dish != jq.OTHER_DISH:
        call2 = ({"ok": True, "portion": sample["true_portion"], "toppings": list(sample["true_toppings"]),
                  "latency_ms": 80.0, "cost_usd": 0.0001} if call2_ok
                 else {"ok": False, "error": "boom", "latency_ms": 40.0})
    vlm = {"ok": True, "dish_id": vlm_dish, "portion": "standard", "toppings": [], "latency_ms": 2000.0,
           "cost_usd": 0.0007}
    return {"sample_id": sample["sample_id"], "true_dish_id": true_dish, "true_portion": sample["true_portion"],
            "true_toppings": sample["true_toppings"], "true_calories": sample["true_calories"],
            "dish_type": sample["dish_type"], "jev_call1": call1, "jev_call2": call2, "vlm": vlm}


class TestSimulation:
    def test_confident_jev_answer_is_used(self):
        out = cmp.simulate_jev_first(_record("bun_cha_ha_noi", "bun_cha_ha_noi", 0.9), 0.5)
        assert out["source"] == "jev" and out["prediction"].dish_id == "bun_cha_ha_noi"
        assert out["latency_ms"] == pytest.approx(180.0) and not out["confident_wrong"]

    def test_low_score_hands_off_to_vlm(self):
        out = cmp.simulate_jev_first(_record("bun_cha_ha_noi", "bun_cha_ha_noi", 0.3), 0.5)
        assert out["source"] == "vlm" and out["prediction"].dish_id == "pho_bo_tai"
        assert out["latency_ms"] == pytest.approx(2100.0)

    @pytest.mark.parametrize("kwargs", [
        {"jev_dish": jq.OTHER_DISH, "conf": 0.99},
        {"jev_dish": "bun_cha_ha_noi", "conf": 0.99, "call1_ok": False},
        {"jev_dish": "bun_cha_ha_noi", "conf": 0.99, "call2_ok": False},
    ])
    def test_other_and_errors_hand_off(self, kwargs):
        out = cmp.simulate_jev_first(_record("bun_cha_ha_noi", **kwargs), 0.5)
        assert out["source"] == "vlm"

    def test_confident_wrong_is_flagged(self):
        out = cmp.simulate_jev_first(_record("bun_cha_ha_noi", "bun_bo_hue", 0.9), 0.5)
        assert out["source"] == "jev" and out["confident_wrong"]

    def test_suggested_dish_threshold_prefers_lowest_on_ties(self):
        rows = [{"threshold": 0.0, "dish_accuracy": 0.8}, {"threshold": 0.3, "dish_accuracy": 0.9},
                {"threshold": 0.5, "dish_accuracy": 0.9}]
        assert cmp.recommend_dish_threshold(rows)["threshold"] == 0.3

    def test_sweep_tradeoff(self, catalogue):
        # One confident-wrong Jev answer (0.6) that the VLM gets right: thresholds above 0.6 fix it.
        records = [
            _record("bun_cha_ha_noi", "bun_cha_ha_noi", 0.95),
            _record("pho_bo_tai", "pho_bo_chin", 0.6, vlm_dish="pho_bo_tai"),
        ]
        rows = cmp.threshold_sweep(records, catalogue)
        low = next(r for r in rows if r["threshold"] == 0.5)
        high = next(r for r in rows if r["threshold"] == 0.7)
        assert low["dish_accuracy"] == 0.5 and low["confident_wrong_rate"] == 0.5
        assert high["dish_accuracy"] == 1.0 and high["handoff_rate"] == 0.5
        assert cmp.recommend_dish_threshold(rows)["threshold"] == 0.65

    def test_image_threshold_separates_good_and_bad(self):
        records = [{"jev_call1": {"ok": True, "usable_prob": p}} for p in (0.9, 0.85, 0.8)]
        extras = [{"expected": "blurry", "jev_call1": {"ok": True, "usable_prob": 0.2, "is_food": 0.9}},
                  {"expected": "dark", "jev_call1": {"ok": True, "usable_prob": 0.3, "is_food": 0.9}}]
        result = cmp.image_threshold_analysis(records, extras)
        sug = result["suggested"]
        assert sug["false_retake_rate"] == 0 and sug["bad_caught_rate"] == 1
        assert 0.3 < sug["threshold"] <= 0.8


# ==============================================================================
# Full script runs with fakes (no network)
# ==============================================================================


class _FixedProvider(BaseVLMProvider):
    def __init__(self, name: str, dish_id: str = "pho_bo_tai", fail: bool = False):
        super().__init__(model_name=name, api_key="mock-key")
        self._dish, self._fail = dish_id, fail

    @property
    def provider_id(self) -> str:
        return f"mock:{self.model_name}"

    async def analyze_image(self, image_bytes, mime_type="image/jpeg", context_notes=None):
        if self._fail:
            raise RuntimeError("simulated parse failure")
        return VLMMealAnalysis(dish_id=self._dish, dish_name="Phở bò tái", dish_type=DishTypeEnum.soup_dish,
                               detected_portion=PortionSizeEnum.standard, confidence=0.9)

    async def analyze_image_with_usage(self, image_bytes, mime_type="image/jpeg", context_notes=None):
        return await self.analyze_image(image_bytes, mime_type), TokenUsage(input_tokens=5000, output_tokens=400)


class TestVlmStandaloneScript:
    def test_dry_run_makes_no_calls(self, monkeypatch, capsys):
        monkeypatch.setattr(vs, "build_runner", lambda *a: pytest.fail("dry run must not build a runner"))
        assert vs.main(["--dry-run", "--limit", "2"]) == 0
        assert "Dry run: no API calls made." in capsys.readouterr().out

    @pytest.mark.parametrize("fail, expected_code", [(False, 0), (True, 1)])
    def test_run_with_fake_providers(self, monkeypatch, tmp_path: Path, fail, expected_code):
        providers = (_FixedProvider("primary", fail=fail), _FixedProvider("fallback", fail=fail))
        monkeypatch.setattr(vs, "build_default_providers", lambda: providers)
        out = tmp_path / "vlm.json"
        code = vs.main(["--limit", "3", "--yes", "--out", str(out)])
        assert code == expected_code
        data = json.loads(out.read_text(encoding="utf-8"))
        assert len(data["records"]) == 3
        summary = data["summary"]
        if fail:
            assert summary["parsed_ok"] == 0 and len(summary["errors"]) == 3
        else:
            assert summary["parse_success_rate"] == 1.0
            assert summary["providers_used"] == {"mock:primary": 3}
        # Recompute from the saved file gives the same verdict without calls.
        assert vs.main(["--recompute", str(out)]) == expected_code

    def test_direct_slot_uses_only_that_provider(self, monkeypatch, tmp_path: Path):
        providers = (_FixedProvider("primary", fail=True), _FixedProvider("fallback"))
        monkeypatch.setattr(vs, "build_default_providers", lambda: providers)
        out = tmp_path / "fb.json"
        assert vs.main(["--slot", "fallback", "--limit", "2", "--yes", "--out", str(out)]) == 0
        data = json.loads(out.read_text(encoding="utf-8"))
        assert data["summary"]["providers_used"] == {"mock:fallback": 2}


class TestCompareScript:
    def test_dry_run_makes_no_calls(self, capsys):
        assert cmp.main(["--dry-run", "--limit", "2"]) == 0
        out = capsys.readouterr().out
        assert "Dry run: no API calls made." in out and "31 options" in out

    def test_run_with_fakes_and_recompute(self, catalogue, tmp_path: Path):
        samples = c.load_split("tune")[:4]
        # Map prepared image bytes -> true dish so the fake Jev "recognizes" the photo.
        truth = {c.prepare_image(c.sample_image_bytes(s)).data: s["true_dish_id"] for s in samples}

        def answer(questions, data):
            if "dish" in questions:
                dish = truth.get(data)
                if dish is None:  # an extra (blurred/dark copy)
                    return _call1_response("pho_bo_tai", 0.5, catalogue, usable=0.1)
                return _call1_response(dish, 0.9, catalogue)
            dish_id = next(d for d, v in catalogue.items()
                           if set(questions) - {"portion"} == {f"{jq.TOPPING_PREFIX}{t['topping_id']}" for t in v["toppings"]})
            return _call2_response(catalogue[dish_id])

        sdk = _FakeSDK(answer)
        jev = jq.JevClient("key", settings.JEV_MODEL, 5.0, client=sdk)
        engine = VLMEngine(primary_provider=_FixedProvider("primary"), fallback_provider=_FixedProvider("fallback"),
                           fallback_enabled=True)
        out = tmp_path / "jev.json"
        assert cmp.main(["--limit", "4", "--yes", "--out", str(out)], jev_client=jev, engine=engine) == 0
        assert sdk.closed

        data = json.loads(out.read_text(encoding="utf-8"))
        assert len(data["samples"]) == 4 and len(data["extras"]) == 4  # 3 blurry + 1 dark from 4 images
        summary = data["summary"]
        assert summary["jev_raw"]["dish_top1_accuracy"] == 1.0
        assert summary["suggested_dish_threshold"]["dish_accuracy"] == 1.0
        assert summary["image_threshold"]["suggested"] is not None
        assert all(call["extra_headers"] == jq.IMAGE_HEADER for call in sdk.calls)
        # No pinned Jev versions exist: the model list and the answering version are kept.
        assert [m["name"] for m in data["config"]["jev_models_available"]] == [settings.JEV_MODEL]
        assert summary["jev_raw"]["models_seen"] == [settings.JEV_MODEL]

        assert cmp.main(["--recompute", str(out)]) == 0

    def test_unknown_jev_model_stops_before_paid_calls(self, catalogue, tmp_path: Path):
        sdk = _FakeSDK(lambda q, d: pytest.fail("no paid call expected"), models=["jev-other"])
        jev = jq.JevClient("key", settings.JEV_MODEL, 5.0, client=sdk)
        engine = VLMEngine(primary_provider=_FixedProvider("primary"), fallback_provider=_FixedProvider("fallback"))
        with pytest.raises(SystemExit, match="not available"):
            cmp.main(["--limit", "1", "--no-extras", "--yes", "--out", str(tmp_path / "x.json")],
                     jev_client=jev, engine=engine)
        assert sdk.calls == []
