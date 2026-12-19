"""Persist scans, uploaded JPEGs, and confirmed meals."""

import logging
from asyncio import to_thread
from contextlib import suppress
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path

from sqlalchemy import select, update
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from backend.app.core.database import Database
from backend.app.models.db_models import MealLog, ScanSession, UnsupportedDishLog
from backend.app.models.schemas import ConfirmMealResponse, ScanOutcome

logger = logging.getLogger(__name__)


def utc_now() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


class ScanChangedError(Exception):
    """The scan became stale before its update could commit."""


@dataclass(frozen=True, slots=True)
class DailyTotals:
    meal_count: int
    calories: int
    protein_g: float
    carbs_g: float
    fat_g: float
    fiber_g: float
    meals_without_macros: int = 0

    @classmethod
    def from_meals(cls, meals: list[MealLog]) -> "DailyTotals":
        return cls(
            meal_count=len(meals),
            calories=sum(meal.calories for meal in meals),
            protein_g=round(sum(meal.protein_g or 0.0 for meal in meals), 1),
            carbs_g=round(sum(meal.carbs_g or 0.0 for meal in meals), 1),
            fat_g=round(sum(meal.fat_g or 0.0 for meal in meals), 1),
            fiber_g=round(sum(meal.fiber_g or 0.0 for meal in meals), 1),
            meals_without_macros=sum(
                None in (meal.protein_g, meal.carbs_g, meal.fat_g) for meal in meals
            ),
        )


class MealStore:
    def __init__(self, database: Database, upload_dir: Path, session_ttl_minutes: int):
        self._sessions = database.sessions
        self._upload_dir = upload_dir
        self._ttl = timedelta(minutes=session_ttl_minutes)

    async def initialize(self) -> None:
        await to_thread(self._upload_dir.mkdir, parents=True, exist_ok=True)
        await self.expire_scans()

    async def add_scan(self, scan_id: str, image: bytes, outcome: ScanOutcome) -> None:
        filename = f"{scan_id}.jpg"
        path = self._upload_dir / filename
        await to_thread(_write_photo, path, image)
        now = utc_now()
        try:
            async with self._sessions.begin() as session:
                session.add(ScanSession(
                    scan_id=scan_id, image_path=filename, created_at=now, expires_at=now + self._ttl,
                    status="open", source=_source(outcome), outcome_json=outcome.model_dump(mode="json"),
                    rejected_dish_ids=[], revision=0,
                ))
                await session.flush()
                _log_unsupported(session, scan_id, outcome, now)
        except SQLAlchemyError:
            await self._discard_unregistered_photo(scan_id, filename)
            raise

    async def _discard_unregistered_photo(self, scan_id: str, filename: str) -> None:
        # After a connection loss, check whether the transaction actually committed.
        try:
            scan = await self.get_scan(scan_id)
            if scan is None or scan.image_path != filename:
                await to_thread((self._upload_dir / filename).unlink, missing_ok=True)
        except (SQLAlchemyError, OSError) as exc:
            logger.warning("Could not check or remove unregistered photo for %s: %s", scan_id, type(exc).__name__)

    async def get_scan(self, scan_id: str) -> ScanSession | None:
        async with self._sessions() as session:
            return await session.get(ScanSession, scan_id)

    async def read_photo(self, scan: ScanSession) -> bytes:
        if scan.image_path is None:
            raise FileNotFoundError
        return await to_thread((self._upload_dir / scan.image_path).read_bytes)

    async def record_rejection(self, scan: ScanSession, dish_id: str, outcome: ScanOutcome) -> None:
        now = utc_now()
        async with self._sessions.begin() as session:
            await _update_open_scan(
                session, scan, now, source=_source(outcome), outcome_json=outcome.model_dump(mode="json"),
                rejected_dish_ids=[*scan.rejected_dish_ids, dish_id],
            )
            _log_unsupported(session, scan.scan_id, outcome, now)

    async def save_meal(
        self, meal: ConfirmMealResponse, scan: ScanSession | None, *,
        user_note: str | None, calories_overridden: bool,
    ) -> None:
        macros = meal.confirmed_macronutrients
        now = utc_now()
        async with self._sessions.begin() as session:
            if scan is not None:
                await _update_open_scan(session, scan, now, status="confirmed")
            session.add(MealLog(
                meal_id=meal.meal_id, scan_id=scan.scan_id if scan else None,
                logged_at=datetime.fromisoformat(meal.logged_at).astimezone(UTC).replace(tzinfo=None),
                dish_id=meal.dish_id, dish_name=meal.dish_name, portion=meal.portion,
                topping_ids=meal.applied_toppings, calories=meal.confirmed_calories,
                protein_g=macros.protein_g if macros else None, carbs_g=macros.carbs_g if macros else None,
                fat_g=macros.fat_g if macros else None, fiber_g=macros.fiber_g if macros else None,
                calories_overridden=calories_overridden, source=scan.source if scan else None,
                user_note=user_note,
            ))
        if scan is not None and scan.image_path is not None:
            await self._remove_closed_photo(scan.scan_id, scan.image_path)

    async def expire_scans(self) -> None:
        async with self._sessions.begin() as session:
            await session.execute(
                update(ScanSession).where(ScanSession.status == "open", ScanSession.expires_at <= utc_now())
                .values(status="expired", revision=ScanSession.revision + 1),
            )
            closed = (await session.execute(
                select(ScanSession.scan_id, ScanSession.image_path)
                .where(ScanSession.status != "open", ScanSession.image_path.is_not(None)),
            )).all()
        for scan_id, filename in closed:
            await self._remove_closed_photo(scan_id, filename)

    async def _remove_closed_photo(self, scan_id: str, filename: str) -> None:
        try:
            await to_thread((self._upload_dir / filename).unlink, missing_ok=True)
            async with self._sessions.begin() as session:
                await session.execute(
                    update(ScanSession).where(ScanSession.scan_id == scan_id, ScanSession.image_path == filename)
                    .values(image_path=None),
                )
        except (OSError, SQLAlchemyError) as exc:
            logger.warning("Could not finish photo cleanup for scan %s: %s", scan_id, type(exc).__name__)

    async def list_meals(self, start: datetime, end: datetime) -> list[MealLog]:
        """List saved meals in a half-open interval with timezone-aware boundaries."""
        async with self._sessions() as session:
            result = await session.scalars(
                select(MealLog).where(*_meal_interval(start, end)).order_by(MealLog.logged_at, MealLog.meal_id),
            )
            return list(result)

    async def daily_totals(self, start: datetime, end: datetime) -> DailyTotals:
        return DailyTotals.from_meals(await self.list_meals(start, end))


async def _update_open_scan(session: AsyncSession, scan: ScanSession, now: datetime, **values) -> None:
    updated = await session.scalar(
        update(ScanSession).where(
            ScanSession.scan_id == scan.scan_id, ScanSession.status == "open",
            ScanSession.revision == scan.revision, ScanSession.expires_at > now,
        ).values(revision=scan.revision + 1, **values).returning(ScanSession.scan_id),
    )
    if updated is None:
        raise ScanChangedError


def _source(outcome: ScanOutcome) -> str | None:
    if outcome.recognition is not None:
        return outcome.recognition.source
    return "vlm" if outcome.telemetry.provider_used else None


def _log_unsupported(session: AsyncSession, scan_id: str, outcome: ScanOutcome, now: datetime) -> None:
    if outcome.recognition is not None and outcome.recognition.unsupported_dish_name is not None:
        session.add(UnsupportedDishLog(
            scan_id=scan_id, dish_name=outcome.recognition.unsupported_dish_name,
            vlm_dish_id=outcome.unsupported_vlm_dish_id, created_at=now,
        ))


def _meal_interval(start: datetime, end: datetime):
    if start.utcoffset() is None or end.utcoffset() is None:
        raise ValueError("Meal interval boundaries must include a timezone.")
    return (
        MealLog.logged_at >= start.astimezone(UTC).replace(tzinfo=None),
        MealLog.logged_at < end.astimezone(UTC).replace(tzinfo=None),
    )


def _write_photo(path: Path, image: bytes) -> None:
    file = path.open("xb")
    try:
        with file:
            file.write(image)
    except OSError:
        with suppress(OSError):
            path.unlink(missing_ok=True)
        raise
