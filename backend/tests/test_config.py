"""Tests for Jev score threshold configuration."""

from runpy import run_path

import pytest
from dotenv import dotenv_values

from backend.app.core import config


THRESHOLD_NAMES = ("JEV_DISH_MIN_SCORE", "JEV_IMAGE_MIN_SCORE")


@pytest.fixture(autouse=True)
def isolate_threshold_settings(monkeypatch):
    for name in THRESHOLD_NAMES:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr("dotenv.load_dotenv", lambda *_: False)


def test_jev_threshold_defaults_match_env_example():
    resolved = run_path(config.__file__)["settings"]
    example = dotenv_values(config.ROOT_DIR / ".env.example")

    assert resolved.JEV_DISH_MIN_SCORE == float(example["JEV_DISH_MIN_SCORE"]) == 0.70
    assert resolved.JEV_IMAGE_MIN_SCORE == float(example["JEV_IMAGE_MIN_SCORE"]) == 0.05


def test_jev_threshold_overrides_allow_both_boundaries(monkeypatch):
    monkeypatch.setenv("JEV_DISH_MIN_SCORE", "0")
    monkeypatch.setenv("JEV_IMAGE_MIN_SCORE", "1")

    resolved = run_path(config.__file__)["settings"]

    assert resolved.JEV_DISH_MIN_SCORE == 0.0
    assert resolved.JEV_IMAGE_MIN_SCORE == 1.0


@pytest.mark.parametrize("name", THRESHOLD_NAMES)
@pytest.mark.parametrize("value", ["", "invalid", "-0.01", "1.01", "NaN", "inf"])
def test_jev_threshold_rejects_invalid_values(monkeypatch, name, value):
    monkeypatch.setenv(name, value)

    with pytest.raises(ValueError, match=name):
        run_path(config.__file__)
