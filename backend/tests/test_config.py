"""Tests for application configuration."""

from runpy import run_path

import pytest
from dotenv import dotenv_values

from backend.app.core import config


THRESHOLD_NAMES = ("JEV_DISH_MIN_SCORE", "JEV_IMAGE_MIN_SCORE")


@pytest.fixture(autouse=True)
def isolate_jev_settings(monkeypatch):
    for name in (*THRESHOLD_NAMES, "JEV_ENABLED", "JEV_MODEL", "JEV_TIMEOUT_SECONDS"):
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


def test_jev_timeout_defaults_match_env_example():
    resolved = run_path(config.__file__)["settings"]
    example = dotenv_values(config.ROOT_DIR / ".env.example")

    assert resolved.JEV_TIMEOUT_SECONDS == float(example["JEV_TIMEOUT_SECONDS"]) == 20
    assert resolved.JEV_ENABLED and example["JEV_ENABLED"] == "true"


@pytest.mark.parametrize("value", ["invalid", "0", "-1", "NaN", "inf"])
def test_jev_timeout_rejects_invalid_values(monkeypatch, value):
    monkeypatch.setenv("JEV_TIMEOUT_SECONDS", value)

    with pytest.raises(ValueError, match="JEV_TIMEOUT_SECONDS"):
        run_path(config.__file__)


def test_jev_model_required_only_when_enabled(monkeypatch):
    monkeypatch.setenv("JEV_MODEL", " ")
    with pytest.raises(ValueError, match="JEV_MODEL"):
        run_path(config.__file__)

    monkeypatch.setenv("JEV_ENABLED", "false")
    assert not run_path(config.__file__)["settings"].JEV_ENABLED


@pytest.mark.parametrize("password", [None, "", "test:password@db"])
def test_postgres_password_setting(monkeypatch, password):
    if password is None:
        monkeypatch.delenv("POSTGRES_PASSWORD", raising=False)
    else:
        monkeypatch.setenv("POSTGRES_PASSWORD", password)

    resolved = run_path(config.__file__)["settings"]

    assert resolved.POSTGRES_PASSWORD == (password or None)
