"""Exercise the held-out benchmark without calling providers."""

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

from backend.app.core.config import settings
from backend.app.data.catalogue import load_catalogue
from backend.app.models.schemas import PhotoAndDish, PhotoCheck, TokenUsage, VLMMealAnalysis
from backend.app.services.jev_service import JevService
from backend.app.services.vlm_engine import VLMEngine, VLMEngineError, VLMInferenceResult
from evaluation.scripts import common, run_benchmark as runner


def test_dry_run_prepares_only_held_out_split(tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(runner.vlm_engine, "analyze_meal_image", AsyncMock(
        side_effect=AssertionError("dry-run must call no model"),
    ))
    output = tmp_path / "test.json"
    assert runner.main(["--dry-run", "--out", str(output)]) == 0
    assert not output.exists()
    printed = capsys.readouterr().out
    assert "30 test images" in printed
    assert "45_degree: 2 / 12 / 1" in printed
    assert "90_degree: 1 / 1 / 13" in printed
    assert "25/30 raw, 33.3% balanced" in printed
    prepared = runner._prepare(common.load_split("test"))
    assert [record.sample_id for record, _ in prepared] == [
        sample["sample_id"] for sample in common.load_split("test")
    ]


@pytest.mark.parametrize("balanced", [False, True])
def test_cli_runs_selected_test_pairs_after_consent(tmp_path, monkeypatch, balanced):
    full_output = tmp_path / "all-test.json"
    subset_output = tmp_path / "balanced.json"
    monkeypatch.setattr(runner, "DEFAULT_OUT", full_output)
    monkeypatch.setattr(runner, "BALANCED_OUT", subset_output)
    options = ["--balanced-subset"] if balanced else []
    output = subset_output if balanced else full_output
    other_output = full_output if balanced else subset_output
    expected = common.read_json(runner.BALANCED_DATASET)["samples"] if balanced else common.load_split("test")
    choice = PhotoAndDish(
        photo=PhotoCheck(is_food=True, food_score=0.9, is_usable=True, score=0.9),
        dish_id="other", dish_score=0.8, is_dish_confident=False,
        alternatives=[], model="jev-test-version", latency_ms=11,
        usage=TokenUsage(input_tokens=20, output_tokens=2),
    )
    check = AsyncMock(return_value=choice)
    analyze = AsyncMock(return_value=VLMInferenceResult(
        analysis=VLMMealAnalysis(
            dish_id="pho_bo_tai", dish_name="Phở bò tái", dish_type="soup_dish", confidence=0.8,
        ),
        provider_used="fake:vlm", latency_ms=25,
        usage=TokenUsage(input_tokens=100, output_tokens=10),
    ))
    fake_engine = SimpleNamespace(
        primary=SimpleNamespace(provider_id="fake:vlm", api_key="mock"),
        primary_timeout_seconds=10, fallback_enabled=False, fallback_timeout_seconds=12,
        analyze_meal_image=analyze,
    )
    monkeypatch.setattr(JevService, "check_photo_and_dish", check)
    monkeypatch.setattr(runner, "vlm_engine", fake_engine)
    monkeypatch.setattr(settings, "TYPESAFE_API_KEY", "mock")
    monkeypatch.setattr(settings, "JEV_MODEL", "jev-latest")
    monkeypatch.setattr(common, "confirm_billed", lambda assume_yes: assume_yes)

    assert runner.main(options) == 0
    assert not output.exists()
    check.assert_not_called()
    analyze.assert_not_called()

    assert runner.main([*options, "--yes"]) == 0
    assert not other_output.exists()
    saved = common.read_json(output)
    assert saved["complete"] and saved["split"] == "test"
    assert saved["selection"] == ("balanced_subset" if balanced else "full_test")
    assert [rec["sample_id"] for rec in saved["samples"]] == [
        sample["sample_id"] for sample in expected
    ]
    assert all(set(rec["outcomes"]) == set(runner.MODES) for rec in saved["samples"])
    assert check.await_count == len(expected)
    assert analyze.await_count == 2 * len(expected)
    baseline = saved["summary"]["vlm_only"]
    assert baseline["portion_accuracy"] == pytest.approx(1 / 3 if balanced else 13 / 30)
    assert baseline["portion_accuracy_angle_portion_balanced"] == pytest.approx(1 / 3)


def test_balanced_dry_run_reports_six_photos_without_calls(tmp_path, monkeypatch, capsys):
    analyze = AsyncMock(side_effect=AssertionError("dry-run must call no model"))
    monkeypatch.setattr(runner.vlm_engine, "analyze_meal_image", analyze)
    output = tmp_path / "balanced.json"
    assert runner.main(["--balanced-subset", "--dry-run", "--out", str(output)]) == 0
    assert not output.exists()
    analyze.assert_not_called()
    printed = capsys.readouterr().out
    assert "6 test images (balanced subset)" in printed
    assert "Up to 12 Jev and 12 primary VLM calls" in printed
    assert "45_degree: 1 / 1 / 1" in printed
    assert "90_degree: 1 / 1 / 1" in printed


def test_balanced_timeout_override_recovers_slow_fallback(tmp_path, monkeypatch, capsys):
    async def primary_never_responds(**kwargs):
        await asyncio.Event().wait()

    async def fallback_responds(**kwargs):
        await asyncio.sleep(0.05)
        return VLMMealAnalysis(
            dish_id="pho_bo_tai", dish_name="Phở bò tái", dish_type="soup_dish", confidence=0.8,
        ), None

    primary = SimpleNamespace(
        provider_id="fake:primary", api_key="mock", analyze_image_with_usage=primary_never_responds,
    )
    fallback = SimpleNamespace(
        provider_id="fake:fallback", api_key="mock", analyze_image_with_usage=fallback_responds,
    )
    engine = VLMEngine(
        primary, fallback, primary_timeout_seconds=0.001,
        fallback_enabled=True, fallback_timeout_seconds=0.001,
    )
    monkeypatch.setattr(runner, "vlm_engine", engine)
    monkeypatch.setattr(settings, "TYPESAFE_API_KEY", "mock")
    monkeypatch.setattr(settings, "JEV_MODEL", "jev-latest")
    monkeypatch.setattr(JevService, "check_photo_and_dish", AsyncMock(return_value=PhotoAndDish(
        photo=PhotoCheck(is_food=True, food_score=0.9, is_usable=True, score=0.9),
        dish_id="other", dish_score=0.8, is_dish_confident=False,
        alternatives=[], model="jev-test-version", latency_ms=1,
    )))

    baseline_path = tmp_path / "baseline.json"
    assert runner.main(["--balanced-subset", "--yes", "--out", str(baseline_path)]) == 0
    baseline = common.read_json(baseline_path)
    assert all(summary["failures"] == 6 for summary in baseline["summary"].values())

    diagnostic_path = tmp_path / "diagnostic.json"
    options = ["--balanced-subset", "--vlm-primary-timeout", "0.002", "--vlm-fallback-timeout", "1",
               "--out", str(diagnostic_path)]
    assert runner.main([*options, "--dry-run"]) == 0
    assert not diagnostic_path.exists()
    printed = capsys.readouterr().out
    assert "fake:primary (0.002 s)" in printed
    assert "fake:fallback (1 s)" in printed
    assert runner.main([*options, "--yes"]) == 0

    diagnostic = common.read_json(diagnostic_path)
    assert diagnostic["config"]["vlm_primary_timeout_seconds"] == 0.002
    assert diagnostic["config"]["vlm_fallback_timeout_seconds"] == 1
    for sample in diagnostic["samples"]:
        for attempt in sample["outcomes"].values():
            assert attempt["status"] == "recognized"
            assert attempt["telemetry"]["provider_used"] == "fake:fallback"
    assert engine.primary_timeout_seconds == engine.fallback_timeout_seconds == 0.001


@pytest.mark.parametrize("option, value", [("--vlm-primary-timeout", "nan"), ("--vlm-fallback-timeout", "0")])
def test_vlm_timeout_overrides_must_be_finite_and_positive(option, value, capsys):
    with pytest.raises(SystemExit) as error:
        runner.main(["--dry-run", option, value])
    assert error.value.code == 2
    assert "must be a finite number greater than zero" in capsys.readouterr().err


def test_balanced_subset_rejects_a_modified_reference(tmp_path, monkeypatch, capsys):
    subset = common.read_json(runner.BALANCED_DATASET)
    subset["samples"][0]["true_calories"] += 1
    path = tmp_path / "subset.json"
    common.write_json(path, subset)
    monkeypatch.setattr(runner, "BALANCED_DATASET", path)
    assert runner.main(["--balanced-subset", "--dry-run"]) == 2
    assert "must match its current test record" in capsys.readouterr().out


def test_balanced_portion_score_gives_equal_weight_to_all_six_cells():
    records = [record for record, _ in runner._prepare(common.load_split("test"))]
    groups = runner._portion_groups(records)
    expected = ["standard" if record.view_angle == "45_degree" else "large" for record in records]
    report = runner._summarize_balanced_portions(groups, expected)
    assert report["portion_accuracy_angle_portion_balanced"] == pytest.approx(1 / 3)
    by_angle = report["portion_by_angle_and_label"]
    assert by_angle["45_degree"]["standard"] == {"n": 12, "correct": 12, "accuracy": 1.0}
    assert by_angle["90_degree"]["large"] == {"n": 13, "correct": 13, "accuracy": 1.0}

    expected[groups["90_degree", "large"][0]] = None
    report = runner._summarize_balanced_portions(groups, expected)
    assert report["portion_accuracy_angle_portion_balanced"] == pytest.approx((1 + 12 / 13) / 6)
    assert report["portion_by_angle_and_label"]["90_degree"]["large"]["n"] == 13


@pytest.mark.asyncio
async def test_paired_recognition_run_checkpoints_results_and_cost_coverage(tmp_path, monkeypatch):
    prepared = runner._prepare(common.load_split("test")[:2])
    first, second = [record for record, _ in prepared]
    output = tmp_path / "test.json"
    usage = TokenUsage(input_tokens=100, output_tokens=12)
    checks = [
        PhotoAndDish(
            photo=PhotoCheck(is_food=True, food_score=0.9, is_usable=False, score=0.02, issue="dark"),
            dish_id=first.true_dish_id, dish_score=0.8, is_dish_confident=True,
            alternatives=[], model="jev-test-version", latency_ms=16, usage=usage,
        ),
        PhotoAndDish(
            photo=PhotoCheck(is_food=True, food_score=0.9, is_usable=True, score=0.9),
            dish_id=second.true_dish_id, dish_score=0.3, is_dish_confident=False,
            alternatives=[], model="jev-test-version", latency_ms=12, usage=usage,
        ),
    ]
    monkeypatch.setattr(JevService, "check_photo_and_dish", AsyncMock(side_effect=checks))
    monkeypatch.setattr(JevService, "portion_and_toppings", AsyncMock(
        side_effect=AssertionError("retake and low score must bypass Jev details"),
    ))
    snapshots = []

    async def recognize(data, mime_type, context_notes=None):
        del mime_type, context_notes
        snapshots.append(common.read_json(output))
        if len(snapshots) == 3:
            raise VLMEngineError("provider error")
        sample = first if data == prepared[0][1].data else second
        analysis = VLMMealAnalysis(
            dish_id=sample.true_dish_id, dish_name="Món thử",
            dish_type=sample.dish_type, detected_portion=sample.true_portion, confidence=0.9,
        )
        return VLMInferenceResult(
            analysis=analysis, provider_used="fake:vlm",
            latency_ms=71, usage=usage, is_fallback=sample is second,
        )

    engine = SimpleNamespace(
        primary=SimpleNamespace(provider_id="fake:vlm"), fallback_enabled=False,
        primary_timeout_seconds=10, fallback_timeout_seconds=12,
        analyze_meal_image=AsyncMock(side_effect=recognize),
    )
    prices = {
        f"typesafe:{settings.JEV_MODEL}": {"input_per_1m": 1.0, "output_per_1m": 0.0},
        "fake:vlm": {"input_per_1m": 1.0, "output_per_1m": 2.0},
    }
    results = await runner.run_benchmark(prepared, output, load_catalogue(), prices, engine, "2.3.0")
    assert common.read_json(output) == results
    assert results["complete"] and results["benchmark_version"] == "2.3.0"
    assert results["config"]["jev_dish_min_score"] == settings.JEV_DISH_MIN_SCORE
    assert results["config"]["jev_image_min_score"] == settings.JEV_IMAGE_MIN_SCORE
    assert snapshots[0]["samples"][0]["outcomes"]["jev_first"]["status"] == "needs_retake"
    assert not snapshots[-1]["complete"]
    assert results["samples"][1]["outcomes"]["jev_first"]["status"] == "failed"
    assert results["samples"][1]["mode_order"] == ["vlm_only", "jev_first"]
    assert results["summary"]["jev_first"]["dish_accuracy"] == 0
    assert results["summary"]["jev_first"]["retake_rate"] == 0.5
    assert results["summary"]["jev_first"]["portion_accuracy_angle_portion_balanced"] is None
    assert results["summary"]["jev_first"]["handoff_rate"] == 0.5
    assert results["summary"]["jev_first"]["complete_cost_scans"] == 1
    assert results["summary"]["jev_first"]["cost_per_scan_mean_usd"] is None
    assert results["summary"]["vlm_only"]["dish_accuracy"] == 1
    assert results["summary"]["vlm_only"]["vlm_usage_rate"] == 1
    assert results["summary"]["vlm_only"]["handoff_rate"] == 0
    assert results["samples"][1]["outcomes"]["vlm_only"]["known_cost_usd"] > 0
    assert results["samples"][1]["outcomes"]["vlm_only"]["cost_usd"] is None
    used_images = [call.args[0] for call in engine.analyze_meal_image.await_args_list]
    assert used_images == [prepared[0][1].data, prepared[1][1].data, prepared[1][1].data]
    with pytest.raises(FileExistsError):
        await runner.run_benchmark(prepared, output, load_catalogue(), prices, engine, "2.3.0")
    assert common.read_json(output) == results
