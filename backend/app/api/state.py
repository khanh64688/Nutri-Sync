"""Shared meal API dependencies."""

from dataclasses import dataclass

from backend.app.data.meal_store import MealStore
from backend.app.services.scan_pipeline import ScanPipeline


@dataclass(slots=True)
class MealState:
    pipeline: ScanPipeline
    catalogue: dict[str, dict]
    store: MealStore
