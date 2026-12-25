from __future__ import annotations

import uuid
from datetime import date

from app.modules.timetable import service
from app.modules.timetable.models import CourseModule


def _module(code: str, start: date, hours: int = 30, slot: str = "morning", intra: str = "exam") -> CourseModule:
    return CourseModule(
        id=uuid.uuid4(), promotion_id=uuid.uuid4(), course_code=code, course_title=code,
        teacher_name="Prof", start_date=start, total_hours=hours, slot=slot, intra_mode=intra,
    )


MONDAY = date(2027, 1, 4)


def test_30h_module_dates() -> None:
    m = _module("A", MONDAY)
    assert service.intra_date(m) == date(2027, 1, 8)  # 1er vendredi
    assert service.final_date(m) == date(2027, 1, 15)  # 2e vendredi
    assert len(service.teaching_days(m)) == 9  # le vendredi du final n'est pas un jour de cours


def test_60h_module_dates() -> None:
    m = _module("B", MONDAY, hours=60)
    assert service.intra_date(m) == date(2027, 1, 15)  # vendredi de la 2e semaine
    assert service.final_date(m) == date(2027, 1, 29)  # 4e vendredi
    assert service.end_date(m) == date(2027, 1, 29)


def test_homework_intra_due_next_monday() -> None:
    m = _module("C", MONDAY, intra="homework")
    friday = [s for s in service.sessions_for_module(m, "Salle 1") if s.date == date(2027, 1, 8)]
    assert friday[0].kind == service.KIND_INTRA_HOMEWORK
    assert "11/01" in (friday[0].note or "")


def test_final_day_has_no_classes_for_parallel_60h_module() -> None:
    long_m = _module("LONG", MONDAY, hours=60, slot="morning")
    short_m = _module("SHORT", MONDAY, hours=30, slot="midday")
    sessions = service.build_sessions([long_m, short_m], "Salle 1", date(2027, 1, 15), date(2027, 1, 15))
    kinds = {(s.course_code, s.kind) for s in sessions}
    # Le final de SHORT tombe le même jour que l'intra de LONG ; aucun cours ce jour-là
    assert ("SHORT", service.KIND_FINAL) in kinds
    assert ("LONG", service.KIND_INTRA) in kinds
    assert all(kind != service.KIND_CLASS for _, kind in kinds)


def test_sessions_use_fixed_slot_and_class_room() -> None:
    m = _module("D", MONDAY, slot="midday")
    first = service.sessions_for_module(m, "Salle 201")[0]
    assert (first.start_time.hour, first.end_time.hour) == (11, 14)
    assert first.room == "Salle 201"


def test_esih_time_zone_follows_haiti_daylight_saving() -> None:
    """Fuseau réel (pas un décalage fixe) : indispensable sous Windows, où tzdata fournit la base des fuseaux."""
    from datetime import UTC, datetime, timedelta

    from app.modules.timetable.service import ESIH_TZ

    winter = datetime(2027, 1, 15, 12, tzinfo=UTC).astimezone(ESIH_TZ)
    summer = datetime(2027, 7, 15, 12, tzinfo=UTC).astimezone(ESIH_TZ)
    assert winter.utcoffset() == timedelta(hours=-5)
    assert summer.utcoffset() == timedelta(hours=-4)
