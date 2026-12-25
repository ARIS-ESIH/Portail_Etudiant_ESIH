from __future__ import annotations

from datetime import UTC, datetime, timedelta

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.dependencies import CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from app.modules.events.models import Event
from app.modules.notifications.models import Notification
from app.modules.resources.models import Resource
from app.modules.timetable.models import CourseModule
from app.modules.timetable.service import today_esih
from app.modules.users.models import Program, Promotion, RoleName
from tests.conftest import create_user_with_role

PASSWORD = "SuperSecret#2027"


async def _ask(client: AsyncClient, question: str) -> dict:
    headers = {}
    if CSRF_COOKIE_NAME in client.cookies:
        headers[CSRF_HEADER_NAME] = client.cookies[CSRF_COOKIE_NAME]
    resp = await client.post("/api/v1/assistant/ask", json={"question": question}, headers=headers)
    assert resp.status_code == 200, resp.text
    body = resp.json()
    assert body["disclaimer"]
    return body


async def _seed(db: AsyncSession):
    prog = Program(code="INFO", label="Sciences Informatiques")
    db.add(prog)
    await db.flush()
    l1 = Promotion(label="L1 Informatique", academic_year="2026-2027", program_id=prog.id)
    l2 = Promotion(label="L2 Informatique", academic_year="2026-2027", program_id=prog.id)
    db.add_all([l1, l2])
    await db.flush()
    # Bloc commencé ce lundi (ou le lundi suivant le week-end) pour que des séances soient à venir
    today = today_esih()
    monday = today - timedelta(days=today.isoweekday() - 1)
    if today.isoweekday() >= 5:
        monday += timedelta(weeks=1)
    l1.room = "Salle 101"
    db.add_all(
        [
            CourseModule(
                promotion_id=l1.id, course_code="ALG101", course_title="Algorithmique",
                teacher_name="Prof. Joseph", start_date=monday, total_hours=30, slot="morning",
                change_note="Déplacé en salle B2",
            ),
            CourseModule(
                promotion_id=l2.id, course_code="SECRET2", course_title="Cours L2 confidentiel",
                teacher_name="Prof. X", start_date=monday, total_hours=30, slot="morning",
                change_note="Annulé",
            ),
        ]
    )
    await db.commit()
    return l1, l2


@pytest.mark.asyncio
async def test_assistant_anonymous_and_guardrails(client: AsyncClient, db_session: AsyncSession) -> None:
    anon = await _ask(client, "Quel est mon prochain cours ?")
    assert any(s["to"] == "/connexion" for s in anon["sources"])

    refused = await _ask(client, "Quelle est ma moyenne ?")
    assert "ne peux pas" in refused["answer"]

    fallback_user, _ = await create_user_with_role(db_session, email="etu.fb@esih.edu")
    await client.post("/api/v1/auth/login", json={"email": fallback_user.email, "password": PASSWORD})
    fb = await _ask(client, "Bonjour toi & moi")
    assert any(s["to"] == "/recherche?q=Bonjour%20toi%20%26%20moi" for s in fb["sources"])


@pytest.mark.asyncio
async def test_assistant_scopes_timetable_to_user_promotion(client: AsyncClient, db_session: AsyncSession) -> None:
    l1, _l2 = await _seed(db_session)
    student, _ = await create_user_with_role(db_session, email="etu.l1@esih.edu")
    student.profile.promotion_id = l1.id
    orphan, _ = await create_user_with_role(db_session, email="etu.nopromo@esih.edu")
    await db_session.commit()

    await client.post("/api/v1/auth/login", json={"email": student.email, "password": PASSWORD})
    nxt = await _ask(client, "Quel est mon prochain cours ?")
    text = " ".join(nxt["bullets"])
    assert "Algorithmique" in text and "confidentiel" not in text

    changes = await _ask(client, "Y a-t-il des changements ?")
    text = " ".join(changes["bullets"])
    assert "B2" in text and "confidentiel" not in text

    search = await client.get("/api/v1/search", params={"q": "Prof"})
    assert search.status_code == 200
    courses = search.json()["courses"]
    assert courses and all("confidentiel" not in c["course_title"] for c in courses)

    # Étudiant sans promotion : aucune séance d'une autre promotion ne doit fuiter
    await client.post("/api/v1/auth/login", json={"email": orphan.email, "password": PASSWORD})
    none = await _ask(client, "Quel est mon prochain cours ?")
    assert "Aucune séance" in none["answer"]
    changes = await _ask(client, "Y a-t-il des changements ?")
    assert changes["answer"].startswith("Aucun changement")


@pytest.mark.asyncio
async def test_assistant_routing_notifications_events_resources_profile(
    client: AsyncClient, db_session: AsyncSession
) -> None:
    student, _ = await create_user_with_role(db_session, email="etu.route@esih.edu")
    other, _ = await create_user_with_role(db_session, email="etu.other@esih.edu")
    teacher, _ = await create_user_with_role(db_session, email="prof.route@esih.edu", role_name=RoleName.TEACHER)
    now = datetime.now(UTC)
    db_session.add_all(
        [
            Notification(recipient_id=student.id, title="Ma notif", body="pour moi"),
            Notification(recipient_id=other.id, title="Notif privée autrui", body="secret"),
            Event(
                title="Examen passé", category="exam", location="A1", starts_at=now - timedelta(days=3),
                ends_at=now - timedelta(days=3, hours=-2), created_by=teacher.id,
            ),
            Event(
                title="Examen final", category="exam", location="A2", starts_at=now + timedelta(days=5),
                ends_at=now + timedelta(days=5, hours=2), created_by=teacher.id,
            ),
            Resource(
                title="Sujet examen 2025", course_name="Algorithmique", resource_type="exam",
                external_url="https://example.org/s", uploader_id=teacher.id, validation_status="approved",
            ),
        ]
    )
    await db_session.commit()
    await client.post("/api/v1/auth/login", json={"email": student.email, "password": PASSWORD})

    notifs = await _ask(client, "Mes notifications")
    text = " ".join(notifs["bullets"])
    assert "Ma notif" in text and "autrui" not in text

    exams = await _ask(client, "Quand a lieu mon prochain examen ?")
    text = " ".join(exams["bullets"])
    assert "Examen final" in text and "passé" not in text

    subjects = await _ask(client, "Anciens sujets d'examen d'algorithmique")
    assert any(s["to"] == "/ressources" for s in subjects["sources"])
    assert "Sujet examen 2025" in " ".join(subjects["bullets"])

    profile = await _ask(client, "Ouvrir mon profil")
    assert any(s["to"] == "/profil" for s in profile["sources"])


@pytest.mark.asyncio
async def test_assistant_usage_cap_returns_429(client: AsyncClient) -> None:
    """Plafond d'usage de l'assistant (annexe C, point 4) : au-delà, réponse 429 avec un message clair."""
    from app.modules.assistant.router import ASSISTANT_MAX_QUESTIONS

    for _ in range(ASSISTANT_MAX_QUESTIONS):
        ok = await client.post("/api/v1/assistant/ask", json={"question": "Mes annonces"})
        assert ok.status_code == 200
    blocked = await client.post("/api/v1/assistant/ask", json={"question": "Mes annonces"})
    assert blocked.status_code == 429
    assert "Patientez" in blocked.json()["detail"]
    assert "Retry-After" in blocked.headers
