"""Offline tests of database URL resolution and local initialization."""

import pytest
from sqlalchemy import text

from backend.app.core.database import Database


@pytest.mark.asyncio
@pytest.mark.parametrize(("url", "expected_password"), [
    ("postgres://nutrisync@db:5432/nutrisync", "test:password@db"),
    ("postgresql+asyncpg://nutrisync@db:5432/nutrisync", "test:password@db"),
    ("postgresql://nutrisync:in-url@db:5432/nutrisync", "in-url"),
])
async def test_postgresql_driver_and_password_are_resolved_without_connecting(url, expected_password):
    database = Database(url, password="test:password@db")
    try:
        assert database.engine.url.drivername == "postgresql+asyncpg"
        assert database.engine.url.password == expected_password
        assert database.engine.url.host == "db"
        assert database.engine.url.port == 5432
    finally:
        await database.aclose()


@pytest.mark.asyncio
async def test_in_memory_database_initializes_with_foreign_keys_enabled():
    database = Database("sqlite:///:memory:")
    try:
        await database.initialize()
        async with database.engine.connect() as connection:
            assert await connection.scalar(text("PRAGMA foreign_keys")) == 1
    finally:
        await database.aclose()


def test_rejects_unknown_database_dialect():
    with pytest.raises(ValueError, match="SQLite or PostgreSQL"):
        Database("mysql://db/nutrisync")
