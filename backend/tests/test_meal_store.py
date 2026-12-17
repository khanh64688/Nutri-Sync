"""Verify transaction rollback and catalogue-gap storage with a real database."""

from datetime import UTC, datetime
from uuid import uuid4

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from backend.app.core.database import Database
from backend.app.data.meal_store import MealStore
from backend.app.models.db_models import UnsupportedDishLog
from backend.app.models.schemas import ConfirmMealResponse, RecognitionResult, ScanOutcome, ScanTelemetry


@pytest.mark.asyncio
async def test_failed_meal_insert_leaves_scan_open_and_photo_intact(tmp_path):
    db = Database(f"sqlite+aiosqlite:///{(tmp_path / 'test.db').as_posix()}")
    store = MealStore(db, tmp_path / "uploads", 15)
    try:
        await db.initialize()
        await store.initialize()
        scan_id = str(uuid4())
        photo = b"prepared JPEG"
        await store.add_scan(scan_id, photo, ScanOutcome(
            status="unsupported", unsupported_vlm_dish_id="mon_thu",
            recognition=RecognitionResult(source="vlm", unsupported_dish_name="Món thử", confidence=0.9),
            telemetry=ScanTelemetry(reason="vlm_only", latency_ms=1, stages=[]),
        ))
        async with db.sessions() as session:
            unsupported = (await session.scalars(select(UnsupportedDishLog))).one()
            assert (unsupported.scan_id, unsupported.vlm_dish_id) == (scan_id, "mon_thu")

        meal = ConfirmMealResponse(
            meal_id=str(uuid4()), logged_at=datetime.now(UTC).isoformat(), dish_id=None,
            dish_name="Món thử", portion=None, confirmed_calories=250, confirmed_macronutrients=None,
        )
        await store.save_meal(meal, None, user_note=None, calories_overridden=True)
        scan = await store.get_scan(scan_id)
        with pytest.raises(IntegrityError):
            await store.save_meal(meal, scan, user_note=None, calories_overridden=True)
        restored = await store.get_scan(scan_id)
        assert restored.status == "open"
        assert restored.revision == 0
        assert await store.read_photo(restored) == photo
    finally:
        await db.aclose()
