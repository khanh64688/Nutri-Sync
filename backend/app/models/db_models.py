"""Database records for scan sessions, confirmed meals, and catalogue gaps."""

from datetime import datetime

from sqlalchemy import JSON, Boolean, CheckConstraint, DateTime, Float, ForeignKey, Index, Integer, String, Text
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


class ScanSession(Base):
    __tablename__ = "scan_sessions"
    __table_args__ = (
        CheckConstraint("status IN ('open', 'confirmed', 'expired')", name="scan_session_status"),
        Index("ix_scan_sessions_status_expires_at", "status", "expires_at"),
    )

    scan_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    image_path: Mapped[str | None] = mapped_column(String(40))
    created_at: Mapped[datetime] = mapped_column(DateTime)
    expires_at: Mapped[datetime] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(12))
    source: Mapped[str | None] = mapped_column(String(3))
    outcome_json: Mapped[dict] = mapped_column(JSON)
    rejected_dish_ids: Mapped[list[str]] = mapped_column(JSON)
    revision: Mapped[int] = mapped_column(Integer)


class MealLog(Base):
    __tablename__ = "meal_logs"

    meal_id: Mapped[str] = mapped_column(String(36), primary_key=True)
    scan_id: Mapped[str | None] = mapped_column(ForeignKey("scan_sessions.scan_id"), unique=True)
    logged_at: Mapped[datetime] = mapped_column(DateTime, index=True)
    dish_id: Mapped[str | None] = mapped_column(String(128))
    dish_name: Mapped[str] = mapped_column(Text)
    portion: Mapped[str | None] = mapped_column(String(8))
    topping_ids: Mapped[list[str]] = mapped_column(JSON)
    calories: Mapped[int] = mapped_column(Integer)
    protein_g: Mapped[float | None] = mapped_column(Float)
    carbs_g: Mapped[float | None] = mapped_column(Float)
    fat_g: Mapped[float | None] = mapped_column(Float)
    fiber_g: Mapped[float | None] = mapped_column(Float)
    calories_overridden: Mapped[bool] = mapped_column(Boolean)
    source: Mapped[str | None] = mapped_column(String(3))
    user_note: Mapped[str | None] = mapped_column(String(500))


class UnsupportedDishLog(Base):
    __tablename__ = "unsupported_dish_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    scan_id: Mapped[str] = mapped_column(ForeignKey("scan_sessions.scan_id"), index=True)
    dish_name: Mapped[str] = mapped_column(Text)
    vlm_dish_id: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime)
