"""Configure the async SQLite or PostgreSQL database and create the initial schema."""

from asyncio import to_thread
from pathlib import Path

from sqlalchemy import event
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from backend.app.core.config import ROOT_DIR
from backend.app.models.db_models import Base


class Database:
    def __init__(self, database_url: str, password: str | None = None):
        url = make_url(database_url)
        self.sqlite_path: Path | None = None
        if url.drivername in {"sqlite", "sqlite+aiosqlite"}:
            url = url.set(drivername="sqlite+aiosqlite")
            if url.database and url.database != ":memory:":
                self.sqlite_path = ROOT_DIR / url.database
                url = url.set(database=str(self.sqlite_path))
        elif url.drivername in {"postgres", "postgresql", "postgresql+asyncpg"}:
            url = url.set(drivername="postgresql+asyncpg")
            if url.password is None and password is not None:
                url = url.set(password=password)
        else:
            raise ValueError("DATABASE_URL must use SQLite or PostgreSQL.")

        self.engine = create_async_engine(url, pool_pre_ping=True)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        if url.get_backend_name() == "sqlite":
            event.listen(self.engine.sync_engine, "connect", _enable_sqlite_foreign_keys)

    async def initialize(self) -> None:
        if self.sqlite_path is not None:
            await to_thread(self.sqlite_path.parent.mkdir, parents=True, exist_ok=True)
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.create_all)

    async def aclose(self) -> None:
        await self.engine.dispose()


def _enable_sqlite_foreign_keys(connection, connection_record) -> None:
    cursor = connection.cursor()
    try:
        cursor.execute("PRAGMA foreign_keys=ON")
    finally:
        cursor.close()
