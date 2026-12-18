"""Application configuration and environment settings for NutriSync.

Loads environment variables from .env file with defaults.
"""

import math
import os
from pathlib import Path
from dotenv import load_dotenv

# Load .env file from project root
ROOT_DIR = Path(__file__).resolve().parent.parent.parent.parent
ENV_PATH = ROOT_DIR / ".env"
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)
else:
    load_dotenv()


def _score_threshold(name: str, default: str) -> float:
    error = f"{name} must be a number between 0.0 and 1.0."
    try:
        score = float(os.getenv(name, default))
    except ValueError:
        raise ValueError(error) from None
    if not 0.0 <= score <= 1.0:
        raise ValueError(error)
    return score


def _positive_seconds(name: str, default: str) -> float:
    error = f"{name} must be a finite number greater than zero."
    try:
        seconds = float(os.getenv(name, default))
    except ValueError:
        raise ValueError(error) from None
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError(error)
    return seconds


class Settings:
    """NutriSync central settings."""

    # Server settings
    ENVIRONMENT: str = os.getenv("ENVIRONMENT", "development")
    HOST: str = os.getenv("HOST", "0.0.0.0")
    PORT: int = int(os.getenv("PORT", "8000"))
    DEBUG: bool = os.getenv("DEBUG", "true").lower() in ("true", "1", "yes")
    CORS_ORIGINS: list[str] = [
        origin.strip()
        for origin in os.getenv(
            "CORS_ORIGINS",
            "http://localhost:3000,http://localhost:5173,http://127.0.0.1:3000,http://127.0.0.1:5173",
        ).split(",")
        if origin.strip()
    ]

    # VLM / AI Core configuration
    # API keys belong to the provider account, shared by any slot using that provider.
    DASHSCOPE_API_KEY: str = os.getenv("DASHSCOPE_API_KEY", "").strip()
    DASHSCOPE_BASE_URL: str = os.getenv(
        "DASHSCOPE_BASE_URL", "https://dashscope-intl.aliyuncs.com/compatible-mode/v1"
    ).strip()
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    # Optional reasoning effort for OpenAI reasoning models ("minimal", "low", ...).
    # Empty = do not send the parameter (model default).
    OPENAI_REASONING_EFFORT: str = os.getenv("OPENAI_REASONING_EFFORT", "").strip()

    # Primary slot: provider ("qwen" | "openai" | "gemini"), model, per-call timeout.
    VLM_PRIMARY_PROVIDER: str = os.getenv("VLM_PRIMARY_PROVIDER", "openai").strip().lower()
    VLM_PRIMARY_MODEL: str = os.getenv("VLM_PRIMARY_MODEL", "gpt-6-luna").strip()
    VLM_PRIMARY_TIMEOUT_SECONDS: float = float(
        os.getenv("VLM_PRIMARY_TIMEOUT_SECONDS", "20")
    )

    # Fallback slot: used only after the primary fails or times out.
    # Its timer starts when the fallback call starts (worst case = both timeouts added).
    VLM_FALLBACK_ENABLED: bool = os.getenv("VLM_FALLBACK_ENABLED", "true").lower() in (
        "true",
        "1",
        "yes",
    )
    VLM_FALLBACK_PROVIDER: str = os.getenv("VLM_FALLBACK_PROVIDER", "qwen").strip().lower()
    VLM_FALLBACK_MODEL: str = os.getenv("VLM_FALLBACK_MODEL", "qwen3.8-flash").strip()
    VLM_FALLBACK_TIMEOUT_SECONDS: float = float(
        os.getenv("VLM_FALLBACK_TIMEOUT_SECONDS", "20")
    )

    # Jev (TypeSafe AI typed decision model) - ADR 0005 / ADR 0008.
    TYPESAFE_API_KEY: str = os.getenv("TYPESAFE_API_KEY", "")
    JEV_ENABLED: bool = os.getenv("JEV_ENABLED", "true").strip().lower() in ("true", "1", "yes")
    # TypeSafe offers only aliases (jev-latest, jev-preview), no pinned version (ADR 0008).
    # The version that actually answers is recorded per call from the API response.
    JEV_MODEL: str = os.getenv("JEV_MODEL", "jev-latest").strip()
    if JEV_ENABLED and not JEV_MODEL:
        raise ValueError("JEV_MODEL must be set when JEV_ENABLED is true.")
    JEV_TIMEOUT_SECONDS: float = _positive_seconds("JEV_TIMEOUT_SECONDS", "20")
    # Initial cutoffs from the tuning set (ADR 0014).
    JEV_DISH_MIN_SCORE: float = _score_threshold("JEV_DISH_MIN_SCORE", "0.70")
    JEV_IMAGE_MIN_SCORE: float = _score_threshold("JEV_IMAGE_MIN_SCORE", "0.05")

    # Paths
    NUTRITION_REF_PATH: Path = (
        ROOT_DIR / os.getenv("NUTRITION_REF_PATH", "backend/app/data/nutrition_ref.json")
    )
    UPLOAD_DIR: Path = ROOT_DIR / os.getenv("UPLOAD_DIR", "backend/app/uploads")
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./backend/app/data/nutrisync.db")
    POSTGRES_PASSWORD: str | None = os.getenv("POSTGRES_PASSWORD") or None
    SCAN_SESSION_TTL_MINUTES: int = int(os.getenv("SCAN_SESSION_TTL_MINUTES", "15"))
    if SCAN_SESSION_TTL_MINUTES <= 0:
        raise ValueError("SCAN_SESSION_TTL_MINUTES must be a positive integer.")


settings = Settings()
