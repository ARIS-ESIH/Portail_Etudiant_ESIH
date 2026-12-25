"""Calcul des séances de l'emploi du temps intensif ESIH.

Fonctionnement de l'université (V1) :
- chaque classe (promotion) a une salle attitrée ;
- les cours ont lieu du lundi au vendredi, de 8 h à 14 h, en deux créneaux de 3 h ;
- une matière garde le même créneau pendant tout son bloc ;
- 30 h = 2 semaines (intra le 1er vendredi, final le 2e) ;
- 60 h = 4 semaines (intra le vendredi de la 2e semaine, final le 4e vendredi) ;
- l'intra se fait en classe sur le créneau ou sous forme de devoir à rendre le lundi suivant ;
- le final est une journée complète d'examens où les niveaux sont mélangés dans plusieurs salles :
  aucun cours n'a lieu ce jour-là pour la classe.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.modules.timetable.models import CourseModule, IntraMode, ModuleSlot

# Haïti applique l'heure d'été (UTC−4 de mars à novembre, UTC−5 sinon) : un décalage fixe serait faux une
# partie de l'année. Le paquet « tzdata » fournit la base des fuseaux là où le système ne l'a pas (Windows).
ESIH_TZ = ZoneInfo("America/Port-au-Prince")

HOURS_PER_DAY = 3
DAY_START = time(8, 0)
DAY_END = time(14, 0)
SLOT_TIMES: dict[str, tuple[time, time]] = {
    ModuleSlot.MORNING.value: (time(8, 0), time(11, 0)),
    ModuleSlot.MIDDAY.value: (time(11, 0), time(14, 0)),
}
SLOT_LABELS = {
    ModuleSlot.MORNING.value: "8 h – 11 h",
    ModuleSlot.MIDDAY.value: "11 h – 14 h",
}
ALLOWED_HOURS = (30, 60)

KIND_CLASS = "cours"
KIND_INTRA = "intra"
KIND_INTRA_HOMEWORK = "intra_devoir"
KIND_FINAL = "final"


def today_esih() -> date:
    return datetime.now(UTC).astimezone(ESIH_TZ).date()


def now_esih() -> datetime:
    return datetime.now(UTC).astimezone(ESIH_TZ)


def duration_weeks(total_hours: int) -> int:
    # 15 h par semaine (5 jours × 3 h)
    return max(1, total_hours // (5 * HOURS_PER_DAY))


def end_date(module: CourseModule) -> date:
    return module.start_date + timedelta(weeks=duration_weeks(module.total_hours)) - timedelta(days=3)


def intra_date(module: CourseModule) -> date:
    weeks = duration_weeks(module.total_hours)
    return module.start_date + timedelta(weeks=max(1, weeks // 2) - 1, days=4)


def final_date(module: CourseModule) -> date:
    return end_date(module)


def teaching_days(module: CourseModule) -> list[date]:
    """Jours de cours (lundi–vendredi), hors jour du final."""
    days: list[date] = []
    d = module.start_date
    last = end_date(module)
    while d <= last:
        if d.isoweekday() <= 5 and d != final_date(module):
            days.append(d)
        d += timedelta(days=1)
    return days


def is_active_on(module: CourseModule, day: date) -> bool:
    return module.start_date <= day <= end_date(module)


@dataclass
class Session:
    date: date
    start_time: time
    end_time: time
    kind: str
    module_id: uuid.UUID
    course_code: str
    course_title: str
    teacher_name: str
    room: str | None
    note: str | None
    change_note: str | None = None

    @property
    def starts_at(self) -> datetime:
        return datetime.combine(self.date, self.start_time, tzinfo=ESIH_TZ)

    @property
    def ends_at(self) -> datetime:
        return datetime.combine(self.date, self.end_time, tzinfo=ESIH_TZ)


def _fmt(d: date) -> str:
    return d.strftime("%d/%m")


def sessions_for_module(module: CourseModule, class_room: str | None) -> list[Session]:
    start, end = SLOT_TIMES.get(module.slot, SLOT_TIMES[ModuleSlot.MORNING.value])
    intra = intra_date(module)
    sessions: list[Session] = []

    def make(day: date, kind: str, s: time, e: time, room: str | None, note: str | None) -> Session:
        return Session(
            date=day,
            start_time=s,
            end_time=e,
            kind=kind,
            module_id=module.id,
            course_code=module.course_code,
            course_title=module.course_title,
            teacher_name=module.teacher_name,
            room=room,
            note=note,
            change_note=module.change_note,
        )

    for day in teaching_days(module):
        if day == intra:
            if module.intra_mode == IntraMode.HOMEWORK.value:
                due = day + timedelta(days=3)
                sessions.append(
                    make(day, KIND_INTRA_HOMEWORK, start, end, class_room,
                         f"Intra : devoir à rendre le lundi {_fmt(due)}")
                )
            else:
                sessions.append(make(day, KIND_INTRA, start, end, class_room, "Examen intra en classe"))
        else:
            sessions.append(make(day, KIND_CLASS, start, end, class_room, None))

    sessions.append(
        make(
            final_date(module),
            KIND_FINAL,
            DAY_START,
            DAY_END,
            module.final_room,
            "Journée d'examens finaux — niveaux mélangés"
            + ("" if module.final_room else " (salle communiquée par l'administration)"),
        )
    )
    return sessions


def build_sessions(
    modules: list[CourseModule], class_room: str | None, start: date, end: date
) -> list[Session]:
    """Séances de la classe entre deux dates incluses.

    Un jour de final, la classe ne suit aucun cours : seules les épreuves sont conservées.
    """
    all_sessions = [s for m in modules for s in sessions_for_module(m, class_room)]
    final_days = {s.date for s in all_sessions if s.kind == KIND_FINAL}
    kept = [
        s
        for s in all_sessions
        if start <= s.date <= end and not (s.date in final_days and s.kind == KIND_CLASS)
    ]
    kept.sort(key=lambda s: (s.date, s.start_time, s.course_code))
    return kept


def module_progress(module: CourseModule, today: date) -> dict:
    days = teaching_days(module)
    done = sum(1 for d in days if d < today)
    return {
        "days_done": done,
        "days_total": len(days),
        "hours_done": min(module.total_hours, done * HOURS_PER_DAY),
    }


def sort_modules(modules: list[CourseModule]) -> list[CourseModule]:
    return sorted(modules, key=lambda m: (m.start_date, SLOT_TIMES.get(m.slot, (DAY_START,))[0], m.course_code))


def overlaps(a_start: date, a_end: date, b_start: date, b_end: date) -> bool:
    return a_start <= b_end and b_start <= a_end
