"""Read confirmed meals and catalogue details for the daily journal."""

from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Annotated
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastapi import APIRouter, Depends, Query, Response

from backend.app.api.errors import ApiError
from backend.app.api.state import Meals
from backend.app.data.meal_store import DailyTotals
from backend.app.models.db_models import MealLog
from backend.app.models.schemas import (
    ApiErrorResponse, CatalogueDishSummary, DailyMealLogResponse, DailySummaryResponse,
    MacroNutrients, MealHistoryEntry,
)

router = APIRouter(responses={422: {"model": ApiErrorResponse}, 500: {"model": ApiErrorResponse}})


@dataclass(frozen=True, slots=True)
class DayWindow:
    day: date
    timezone: str
    start: datetime
    end: datetime


def _day_window(
    selected_date: Annotated[str | None, Query(alias="date", pattern=r"^\d{4}-\d{2}-\d{2}$")] = None,
    timezone: Annotated[str, Query(min_length=1, max_length=128)] = "Asia/Ho_Chi_Minh",
) -> DayWindow:
    try:
        zone = ZoneInfo(timezone)
    except (ZoneInfoNotFoundError, ValueError) as exc:
        raise ApiError(422, "invalid_timezone", "Múi giờ không hợp lệ.") from exc

    try:
        day = date.fromisoformat(selected_date) if selected_date is not None else datetime.now(zone).date()
        start = datetime.combine(day, time.min, zone).astimezone(UTC)
        end = datetime.combine(day + timedelta(days=1), time.min, zone).astimezone(UTC)
    except (ValueError, OverflowError) as exc:
        raise ApiError(422, "invalid_date", "Ngày không hợp lệ.") from exc
    return DayWindow(day, timezone, start, end)


Day = Annotated[DayWindow, Depends(_day_window)]


def _history_entry(meal: MealLog, catalogue: dict[str, dict]) -> MealHistoryEntry:
    macros = None
    if None not in (meal.protein_g, meal.carbs_g, meal.fat_g):
        macros = MacroNutrients(
            protein_g=meal.protein_g, carbs_g=meal.carbs_g, fat_g=meal.fat_g, fiber_g=meal.fiber_g,
        )
    dish = catalogue.get(meal.dish_id, {})
    topping_names = {topping["topping_id"]: topping["name"] for topping in dish.get("toppings", [])}
    return MealHistoryEntry(
        meal_id=meal.meal_id, logged_at=meal.logged_at.replace(tzinfo=UTC).isoformat(),
        dish_id=meal.dish_id, dish_name=meal.dish_name, portion=meal.portion,
        confirmed_calories=meal.calories, confirmed_macronutrients=macros,
        applied_toppings=meal.topping_ids,
        topping_names=[topping_names.get(topping_id, topping_id) for topping_id in meal.topping_ids],
        calories_overridden=meal.calories_overridden, user_note=meal.user_note,
    )


def _summary(window: DayWindow, totals: DailyTotals) -> DailySummaryResponse:
    return DailySummaryResponse(
        date=window.day, timezone=window.timezone, meal_count=totals.meal_count,
        calories=totals.calories, meals_without_macros=totals.meals_without_macros,
        macronutrients=MacroNutrients(
            protein_g=totals.protein_g, carbs_g=totals.carbs_g,
            fat_g=totals.fat_g, fiber_g=totals.fiber_g,
        ),
    )


@router.get("/meals", tags=["meals"])
async def list_meals(state: Meals, window: Day, response: Response) -> DailyMealLogResponse:
    response.headers["Cache-Control"] = "no-store"
    meals = await state.store.list_meals(window.start, window.end)
    return DailyMealLogResponse(
        meals=[_history_entry(meal, state.catalogue) for meal in meals],
        summary=_summary(window, DailyTotals.from_meals(meals)),
    )


@router.get("/summary/daily", tags=["summary"])
async def daily_summary(state: Meals, window: Day, response: Response) -> DailySummaryResponse:
    response.headers["Cache-Control"] = "no-store"
    totals = await state.store.daily_totals(window.start, window.end)
    return _summary(window, totals)


@router.get("/catalogue/dishes", tags=["catalogue"])
async def catalogue_dishes(state: Meals) -> list[CatalogueDishSummary]:
    return [CatalogueDishSummary.model_validate(dish) for dish in state.catalogue.values()]
