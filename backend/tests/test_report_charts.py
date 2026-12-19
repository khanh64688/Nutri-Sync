"""Offline regression tests for TASK-4.2 reporting from saved benchmark records."""

import pytest

from backend.app.data.catalogue import load_catalogue
from evaluation.scripts import common
from evaluation.scripts import generate_report_charts as report
from evaluation.scripts import run_benchmark as runner


@pytest.mark.parametrize("balanced,path", [(False, runner.DEFAULT_OUT), (True, runner.BALANCED_OUT)])
def test_saved_report_matches_runner_and_preserves_missing_values(balanced, path):
    saved = common.read_json(path)
    result = report.analyze_run(path, balanced=balanced, catalogue=load_catalogue())
    assert result["n"] == (6 if balanced else 30)
    for mode in runner.MODES:
        metrics = result["modes"][mode]
        assert {key: metrics[key] for key in saved["summary"][mode]} == saved["summary"][mode]
        assert sum(metrics["error_groups"].values()) == result["n"]
        assert sum(group["estimates"] for group in metrics["nutrition_by_type"].values()) == (
            result["n"] - metrics["no_estimate"]
        )
        assert sum(sum(cells.values()) for cells in metrics["portion_confusion"].values()) == result["n"]
    if not balanced:
        assert result["paired"]["shared_estimates"] == 26
        assert result["modes"]["jev_first"]["confident_wrong_ids"] == ["SMP-003", "SMP-047"]
        vlm = result["modes"]["vlm_only"]
        assert vlm["portion_by_label"]["small"]["precision"] is None
        assert vlm["cost_per_scan_mean_usd"] is None
        assert vlm["known_cost_per_scan_lower_bound_usd"] > 0.0008
        retake = next(row for row in result["samples"] if row["sample_id"] == "SMP-014")
        assert retake["outcomes"]["jev_first"]["estimated_calories"] is None
        assert retake["outcomes"]["jev_first"]["signed_error_kcal"] is None


@pytest.mark.parametrize("corruption", ["incomplete", "wrong_label", "missing_pair", "duplicate_sample"])
def test_reject_invalid_saved_runs(tmp_path, corruption):
    saved = common.read_json(runner.DEFAULT_OUT)
    if corruption == "incomplete":
        saved["complete"] = False
    elif corruption == "wrong_label":
        saved["samples"][0]["true_calories"] += 1
    elif corruption == "missing_pair":
        del saved["samples"][0]["outcomes"]["vlm_only"]
    else:
        saved["samples"][1] = saved["samples"][0]
    path = tmp_path / "bad.json"
    common.write_json(path, saved)
    with pytest.raises(ValueError):
        report.analyze_run(path, balanced=False, catalogue=load_catalogue())


def test_cli_writes_metrics_and_matching_chart_assets(tmp_path, monkeypatch):
    # A reporting-only command must never ask for approval or invoke the recognizer.
    def unexpected_call(*args, **kwargs):
        raise AssertionError("report generation must not call providers")

    monkeypatch.setattr(common, "confirm_billed", unexpected_call)
    monkeypatch.setattr(runner.ScanPipeline, "scan", unexpected_call)
    monkeypatch.setattr(report.plt, "show", unexpected_call)
    out, assets = tmp_path / "figures", tmp_path / "report"
    assert report.main(["--out-dir", str(out), "--report-assets", str(assets)]) == 0
    metrics = common.read_json(out / "metrics.json")
    assert metrics["full_test"]["n"] == 30
    assert metrics["balanced_subset"]["n"] == 6
    pngs = {path.stem for path in out.glob("*.png")}
    assert len(pngs) == 5
    assert pngs == {path.stem for path in assets.glob("*.pdf")}
    assert all(path.read_bytes().startswith(b"\x89PNG") for path in out.glob("*.png"))
    assert all(path.read_bytes().startswith(b"%PDF") for path in assets.glob("*.pdf"))
