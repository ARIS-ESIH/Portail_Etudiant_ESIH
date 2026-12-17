from __future__ import annotations

import enum
import uuid
from datetime import UTC, datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class FeedbackStatus(str, enum.Enum):
    NEW = "new"
    TRIAGED = "triaged"
    RESOLVED = "resolved"


class Feedback(Base):
    """Retour d'expérience utilisateur — signaler un problème ou proposer une idée (F12)."""

    __tablename__ = "feedbacks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    category: Mapped[str] = mapped_column(String(24), nullable=False, default="bug")
    message: Mapped[str] = mapped_column(Text, nullable=False)
    page_url: Mapped[str] = mapped_column(String(255), nullable=False, default="/")
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default=FeedbackStatus.NEW.value, index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False, index=True
    )

