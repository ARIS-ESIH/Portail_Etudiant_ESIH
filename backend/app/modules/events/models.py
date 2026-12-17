from __future__ import annotations

import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class OrganizerType(str, enum.Enum):
    SCHOOL = "school"
    CLUB = "club"


class EventCategory(str, enum.Enum):
    EXAM = "exam"
    DEADLINE = "deadline"
    SCHOOL_EVENT = "school_event"
    CLUB_EVENT = "club_event"


class Event(Base):
    """Événement du calendrier académique et associatif (F4 — Section 3.3)."""

    __tablename__ = "events"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False, default="")
    category: Mapped[str] = mapped_column(
        String(32), nullable=False, default=EventCategory.SCHOOL_EVENT.value, index=True
    )
    location: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    organizer_type: Mapped[str] = mapped_column(
        String(16), nullable=False, default=OrganizerType.SCHOOL.value
    )
    organizer_name: Mapped[str] = mapped_column(String(120), nullable=False, default="ESIH")
    promotion_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("promotions.id", ondelete="SET NULL"), nullable=True, index=True
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )

