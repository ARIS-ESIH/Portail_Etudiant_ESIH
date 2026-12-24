from __future__ import annotations

import enum
import uuid
from datetime import UTC, date, datetime

from sqlalchemy import Date, DateTime, ForeignKey, Integer, String, Uuid
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base


class ModuleSlot(str, enum.Enum):
    """Créneau quotidien fixe d'une matière pendant tout son bloc intensif."""

    MORNING = "morning"  # 08 h 00 – 11 h 00
    MIDDAY = "midday"  # 11 h 00 – 14 h 00


class IntraMode(str, enum.Enum):
    """Forme de l'évaluation intra (vendredi de mi-parcours)."""

    EXAM = "exam"  # examen en classe sur le créneau de la matière
    HOMEWORK = "homework"  # devoir remis le vendredi, à rendre le lundi suivant


class CourseModule(Base):
    """Matière enseignée en mode intensif pour une classe (promotion).

    Une matière de 30 h dure 2 semaines (3 h/jour, du lundi au vendredi) et une matière
    de 60 h dure 4 semaines. L'intra a lieu le vendredi de mi-parcours, le final le
    dernier vendredi (journée complète d'examens, tous niveaux mélangés).
    Les séances ne sont pas stockées : elles sont calculées à partir du module.
    """

    __tablename__ = "course_modules"

    id: Mapped[uuid.UUID] = mapped_column(Uuid(as_uuid=True), primary_key=True, default=uuid.uuid4)
    promotion_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True), ForeignKey("promotions.id", ondelete="CASCADE"), nullable=False, index=True
    )
    course_code: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    course_title: Mapped[str] = mapped_column(String(160), nullable=False)
    teacher_name: Mapped[str] = mapped_column(String(120), nullable=False)
    # Lundi de début du bloc
    start_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    # 30 h (2 semaines) ou 60 h (4 semaines)
    total_hours: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    slot: Mapped[str] = mapped_column(String(16), nullable=False, default=ModuleSlot.MORNING.value)
    intra_mode: Mapped[str] = mapped_column(String(16), nullable=False, default=IntraMode.EXAM.value)
    # Salle d'examen final (les niveaux sont mélangés dans plusieurs salles) : facultatif
    final_room: Mapped[str | None] = mapped_column(String(64), nullable=True)
    change_note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(UTC), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        onupdate=lambda: datetime.now(UTC),
        nullable=False,
    )
