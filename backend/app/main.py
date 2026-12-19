"""FastAPI entry point for NutriSync."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.app.api.endpoints.journal import router as journal_router
from backend.app.api.endpoints.meals import router
from backend.app.api.errors import register_error_handlers
from backend.app.api.state import MealState
from backend.app.core.config import settings
from backend.app.core.database import Database
from backend.app.data.catalogue import load_catalogue
from backend.app.data.meal_store import MealStore
from backend.app.services.scan_pipeline import ScanPipeline


def create_app(
    *, pipeline: ScanPipeline | None = None, database_url: str | None = None, upload_dir: Path | None = None,
) -> FastAPI:
    @asynccontextmanager
    async def lifespan(app: FastAPI):
        catalogue = load_catalogue()
        recognizer = pipeline if pipeline is not None else ScanPipeline(catalogue=catalogue)
        database = Database(database_url or settings.DATABASE_URL, settings.POSTGRES_PASSWORD)
        try:
            await database.initialize()
            store = MealStore(database, upload_dir or settings.UPLOAD_DIR, settings.SCAN_SESSION_TTL_MINUTES)
            await store.initialize()
            app.state.meals = MealState(recognizer, catalogue, store)
            try:
                yield
            finally:
                del app.state.meals
        finally:
            try:
                await recognizer.aclose()
            finally:
                await database.aclose()

    app = FastAPI(title="NutriSync", lifespan=lifespan)
    register_error_handlers(app)
    app.add_middleware(
        CORSMiddleware, allow_origins=settings.CORS_ORIGINS,
        allow_methods=["GET", "POST"], allow_headers=["Content-Type"],
    )
    app.include_router(router, prefix="/api/v1")
    app.include_router(journal_router, prefix="/api/v1")
    return app


app = create_app()
