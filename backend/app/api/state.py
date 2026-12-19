"""Shared meal API dependencies."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from backend.app.data.meal_store import MealStore
from backend.app.services.scan_pipeline import ScanPipeline


@dataclass(slots=True)
class MealState:
    pipeline: ScanPipeline
    catalogue: dict[str, dict]
    store: MealStore


async def _meal_state(request: Request) -> MealState:
    return request.app.state.meals


Meals = Annotated[MealState, Depends(_meal_state)]
