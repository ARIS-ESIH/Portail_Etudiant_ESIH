from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.dependencies import CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from app.modules.users.models import Program, Promotion, RoleName
from tests.conftest import create_user_with_role, make_totp_code


async def _seed_promotions(db: AsyncSession) -> tuple[Promotion, Promotion]:
    prog = Program(code="INFO", label="Sciences Informatiques")
    db.add(prog)
    await db.flush()
    promo_l1 = Promotion(label="L1 Informatique", academic_year="2026-2027", program_id=prog.id)
    promo_l2 = Promotion(label="L2 Informatique", academic_year="2026-2027", program_id=prog.id)
    db.add_all([promo_l1, promo_l2])
    await db.commit()
    await db.refresh(promo_l1)
    await db.refresh(promo_l2)
    return promo_l1, promo_l2


@pytest.mark.asyncio
async def test_announcements_promotion_targeting_and_delegate_rbac(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    promo_l1, promo_l2 = await _seed_promotions(db_session)

    # Créer admin (2FA), délégué L1, étudiant L1 et étudiant L2
    _, admin_secret = await create_user_with_role(
        db_session, email="admin.s2@esih.edu", role_name=RoleName.ADMIN, enable_totp=True
    )
    assert admin_secret is not None

    delegate_l1, _ = await create_user_with_role(
        db_session, email="delegue.l1@esih.edu", role_name=RoleName.DELEGATE
    )
    delegate_l1.profile.promotion_id = promo_l1.id

    student_l1, _ = await create_user_with_role(
        db_session, email="etudiant.l1@esih.edu", role_name=RoleName.STUDENT
    )
    student_l1.profile.promotion_id = promo_l1.id

    student_l2, _ = await create_user_with_role(
        db_session, email="etudiant.l2@esih.edu", role_name=RoleName.STUDENT
    )
    student_l2.profile.promotion_id = promo_l2.id
    await db_session.commit()

    # Admin publie une annonce globale et une annonce ciblée L2
    await client.post(
        "/api/v1/auth/login",
        json={
            "email": "admin.s2@esih.edu",
            "password": "SuperSecret#2027",
            "totp_code": make_totp_code(admin_secret),
        },
    )
    csrf = {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}

    r_global = await client.post(
        "/api/v1/announcements",
        json={
            "title": "Rentrée académique",
            "content": "Bienvenue à tous les étudiants de l'ESIH.",
            "target_scope": "global",
            "is_pinned": True,
        },
        headers=csrf,
    )
    assert r_global.status_code == 201

    r_l2 = await client.post(
        "/api/v1/announcements",
        json={
            "title": "Examen L2 uniquement",
            "content": "Le cours d'algorithmique est déplacé en salle B2.",
            "target_scope": "promotions",
            "target_promotion_ids": [str(promo_l2.id)],
        },
        headers=csrf,
    )
    assert r_l2.status_code == 201

    # Délégué L1 ne peut pas publier en global ni pour L2, mais peut publier pour L1
    await client.post(
        "/api/v1/auth/login",
        json={"email": "delegue.l1@esih.edu", "password": "SuperSecret#2027"},
    )
    csrf = {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}

    forbidden_global = await client.post(
        "/api/v1/announcements",
        json={"title": "Test global", "content": "Tentative non autorisée", "target_scope": "global"},
        headers=csrf,
    )
    assert forbidden_global.status_code == 403

    ok_l1 = await client.post(
        "/api/v1/announcements",
        json={
            "title": "Info L1",
            "content": "Réunion de promotion vendredi à 14h.",
            "target_scope": "promotions",
            "target_promotion_ids": [str(promo_l1.id)],
        },
        headers=csrf,
    )
    assert ok_l1.status_code == 201

    # Étudiant L1 voit uniquement Global + Info L1 (JAMAIS Examen L2)
    await client.post(
        "/api/v1/auth/login",
        json={"email": "etudiant.l1@esih.edu", "password": "SuperSecret#2027"},
    )
    list_l1 = await client.get("/api/v1/announcements")
    assert list_l1.status_code == 200
    titles_l1 = [a["title"] for a in list_l1.json()]
    assert "Rentrée académique" in titles_l1
    assert "Info L1" in titles_l1
    assert "Examen L2 uniquement" not in titles_l1

    # Un étudiant ne peut pas publier d'annonce
    csrf = {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}
    student_post = await client.post(
        "/api/v1/announcements",
        json={"title": "Spam", "content": "Interdit aux étudiants", "target_scope": "global"},
        headers=csrf,
    )
    assert student_post.status_code == 403


@pytest.mark.asyncio
async def test_events_and_ical_export(client: AsyncClient, db_session: AsyncSession) -> None:
    _, admin_secret = await create_user_with_role(
        db_session, email="admin.ev@esih.edu", role_name=RoleName.ADMIN, enable_totp=True
    )
    assert admin_secret is not None

    await client.post(
        "/api/v1/auth/login",
        json={
            "email": "admin.ev@esih.edu",
            "password": "SuperSecret#2027",
            "totp_code": make_totp_code(admin_secret),
        },
    )
    csrf = {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}

    created = await client.post(
        "/api/v1/events",
        json={
            "title": "Salon ARIS 2027",
            "description": "Présentation officielle du Portail Étudiant.",
            "category": "club_event",
            "location": "Auditorium ESIH",
            "starts_at": "2027-04-15T14:00:00Z",
            "ends_at": "2027-04-15T17:00:00Z",
            "organizer_type": "club",
            "organizer_name": "ARIS",
        },
        headers=csrf,
    )
    assert created.status_code == 201

    ical = await client.get("/api/v1/events/ical")
    assert ical.status_code == 200
    assert "text/calendar" in ical.headers["content-type"]
    assert "BEGIN:VCALENDAR" in ical.text
    assert "SUMMARY:Salon ARIS 2027" in ical.text
    assert "END:VCALENDAR" in ical.text


@pytest.mark.asyncio
async def test_timetable_csv_import_and_student_view(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    promo_l1, _ = await _seed_promotions(db_session)
    _, admin_secret = await create_user_with_role(
        db_session, email="admin.tt@esih.edu", role_name=RoleName.ADMIN, enable_totp=True
    )
    assert admin_secret is not None

    student, _ = await create_user_with_role(
        db_session, email="etudiant.tt@esih.edu", role_name=RoleName.STUDENT
    )
    student.profile.promotion_id = promo_l1.id
    await db_session.commit()

    await client.post(
        "/api/v1/auth/login",
        json={
            "email": "admin.tt@esih.edu",
            "password": "SuperSecret#2027",
            "totp_code": make_totp_code(admin_secret),
        },
    )
    csrf = {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}

    csv_content = (
        "course_code,course_title,teacher_name,room,day_of_week,start_time,end_time,change_note\n"
        "INF101,Algorithmique,Prof. Jean,Salle A1,1,08:00,10:00,\n"
        "MAT102,Algèbre linéaire,Prof. Paul,Salle B3,2,10:30,12:30,Changement de salle\n"
    )
    imported = await client.post(
        "/api/v1/timetable/import-csv",
        data={"promotion_id": str(promo_l1.id), "week_label": "standard", "replace_existing": "true"},
        files={"file": ("emploi.csv", csv_content.encode("utf-8"), "text/csv")},
        headers=csrf,
    )
    assert imported.status_code == 201
    assert imported.json()["imported_count"] == 2

    # L'étudiant L1 consulte son emploi du temps sans préciser promotion_id
    await client.post(
        "/api/v1/auth/login",
        json={"email": "etudiant.tt@esih.edu", "password": "SuperSecret#2027"},
    )
    tt = await client.get("/api/v1/timetable")
    assert tt.status_code == 200
    entries = tt.json()
    assert len(entries) == 2
    assert entries[0]["course_code"] == "INF101"
    assert entries[1]["change_note"] == "Changement de salle"

