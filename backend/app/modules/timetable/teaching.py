"""Ce qu'un enseignant enseigne, d'après le planning intensif (matrice RBAC : « ses cours »)."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.text import normalize_label
from app.modules.timetable.models import CourseModule
from app.modules.users.models import User


@dataclass
class Teaching:
    courses: set[str] = field(default_factory=set)  # codes et intitulés normalisés
    promotion_ids: set[uuid.UUID] = field(default_factory=set)


async def teaching_of(db: AsyncSession, teacher: User) -> Teaching:
    name = teacher.profile.display_name if teacher.profile else ""
    result = Teaching()
    if not name:
        return result
    key = normalize_label(name)
    query = select(CourseModule.teacher_name, CourseModule.course_code, CourseModule.course_title,
                   CourseModule.promotion_id)
    for teacher_name, code, title, promo_id in (await db.execute(query)).all():
        if normalize_label(teacher_name) == key:
            result.courses.update({normalize_label(code), normalize_label(title)})
            result.promotion_ids.add(promo_id)
    return result
