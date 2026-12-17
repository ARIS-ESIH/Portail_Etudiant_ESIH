from __future__ import annotations

import uuid
from datetime import UTC, datetime, time

from sqlalchemy import DateTime, ForeignKey, Integer, String, Time, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class TimetableEntry(Base):
    """Séance de cours dans l'emploi du temps par promotion (F5 — Section 3.3)."""

    __tablename__ = "timetable_entries"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    course_code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    course_title: Mapped[str] = mapped_column(String(160), nullable=False)
    teacher_name: Mapped[str] = mapped_column(String(120), nullable=False)
    room: Mapped[str] = mapped_column(String(64), nullable=False)
    # 1 = Lundi ... 7 = Dimanche
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False, index=True)
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)
    promotion_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("promotions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    week_label: Mapped[str] = mapped_column(String(32), nullable=False, default="standard", index=True)
    change_note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )

