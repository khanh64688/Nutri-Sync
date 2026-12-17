"""Unit tests for validating the Ground Truth benchmark dataset.

Part of NutriSync Phase 0 / Sprint 1 (TASK-0.2).
"""

import json
from pathlib import Path
import pytest

DATASET_DIR = Path(__file__).resolve().parent.parent.parent / "evaluation" / "dataset"
IMAGES_DIR = DATASET_DIR / "images"
GROUND_TRUTH_FILE = DATASET_DIR / "ground_truth.json"


@pytest.fixture(scope="module")
def ground_truth_data():
    """Load ground_truth.json."""
    assert GROUND_TRUTH_FILE.exists(), f"ground_truth.json not found at {GROUND_TRUTH_FILE}"
    with open(GROUND_TRUTH_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


class TestGroundTruthDataset:
    """Validate Ground Truth benchmark dataset."""

    def test_metadata_and_counts(self, ground_truth_data: dict):
        """Ensure 60 total samples across 30 dishes."""
        assert ground_truth_data.get("total_samples") == 60
        assert ground_truth_data.get("total_dishes") == 30
        samples = ground_truth_data.get("samples", [])
        assert len(samples) == 60, f"Expected 60 samples, got {len(samples)}"

    def test_samples_integrity(self, ground_truth_data: dict):
        """Verify each sample record has all required fields and valid data."""
        samples = ground_truth_data.get("samples", [])
        seen_images = set()

        for s in samples:
            image_name = s.get("image_name")
            assert image_name, "Sample missing image_name"
            assert image_name not in seen_images, f"Duplicate image_name: {image_name}"
            seen_images.add(image_name)

            # Check image file exists on disk and is non-empty
            img_file = IMAGES_DIR / image_name
            assert img_file.exists(), f"Image file missing on disk: {img_file}"
            assert img_file.stat().st_size > 0, f"Empty image file: {img_file}"

            # Check dish info
            assert s.get("true_dish_id"), f"Missing true_dish_id in {image_name}"
            assert s.get("true_dish_name"), f"Missing true_dish_name in {image_name}"
            assert s.get("view_angle") in ["45_degree", "90_degree"]
            assert s.get("true_portion") in ["small", "standard", "large"]

            # Check calories and macros
            assert s.get("true_calories", 0) > 0, f"Invalid calories in {image_name}"
            macros = s.get("true_macronutrients", {})
            for m in ["protein_g", "carbs_g", "fat_g"]:
                assert m in macros, f"Missing macro '{m}' in {image_name}"
                assert macros[m] >= 0, f"Macro '{m}' cannot be negative in {image_name}"



SPLITS_FILE = DATASET_DIR / "splits.json"


@pytest.fixture(scope="module")
def splits_data():
    """Load splits.json (tune/test split, ADR 0007)."""
    assert SPLITS_FILE.exists(), f"splits.json not found at {SPLITS_FILE}"
    with open(SPLITS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


class TestTuneTestSplit:
    """Validate the 30/30 tune/test split used by TASK-1.5 and TASK-4.1."""

    def test_sizes_and_disjoint(self, splits_data: dict, ground_truth_data: dict):
        tune, test = splits_data["tune"], splits_data["test"]
        assert len(tune) == 30 and len(test) == 30
        assert len(set(tune)) == 30 and len(set(test)) == 30, "Duplicate sample_id in a set"
        assert not set(tune) & set(test), "tune and test overlap"
        all_ids = {s["sample_id"] for s in ground_truth_data["samples"]}
        assert set(tune) | set(test) == all_ids, "Split must cover every sample exactly once"

    @pytest.mark.parametrize("set_name", ["tune", "test"])
    def test_one_image_per_dish_and_balanced(
        self, set_name: str, splits_data: dict, ground_truth_data: dict
    ):
        by_id = {s["sample_id"]: s for s in ground_truth_data["samples"]}
        samples = [by_id[sid] for sid in splits_data[set_name]]
        dishes = [s["true_dish_id"] for s in samples]
        assert len(set(dishes)) == 30, f"{set_name}: each dish must appear exactly once"
        angles = [s["view_angle"] for s in samples]
        assert angles.count("45_degree") == 15 and angles.count("90_degree") == 15


def test_balanced_subset_copies_first_held_out_record_in_each_cell(
    ground_truth_data: dict, splits_data: dict,
):
    path = DATASET_DIR / "subsets" / "ground_truth_angle_portion_balanced.json"
    with path.open(encoding="utf-8") as file:
        subset = json.load(file)

    assert subset["source_benchmark_version"] == ground_truth_data["version"]
    assert subset["source_split"] == "test"
    source = {sample["sample_id"]: sample for sample in ground_truth_data["samples"]}
    first_per_cell = {}
    for sample_id in splits_data["test"]:
        sample = source[sample_id]
        cell = sample["view_angle"], sample["true_portion"]
        first_per_cell.setdefault(cell, sample)

    expected_cells = [
        (angle, portion)
        for angle in ("45_degree", "90_degree")
        for portion in ("small", "standard", "large")
    ]
    records = subset["samples"]
    assert subset["total_samples"] == len(records) == len(expected_cells)
    assert subset["total_dishes"] == len({sample["true_dish_id"] for sample in records})
    assert records == [first_per_cell[cell] for cell in expected_cells]
