from __future__ import annotations

from datetime import date
from pathlib import Path

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.modules.auth.dependencies import CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from app.modules.timetable.models import CourseModule
from app.modules.users.models import Program, Promotion, RoleName
from tests.conftest import create_user_with_role, make_totp_code


@pytest.mark.asyncio
async def test_resources_upload_security_validation_and_rbac(
    client: AsyncClient,
    db_session: AsyncSession,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "storage_local_path", str(tmp_path))

    await create_user_with_role(db_session, email="etu.res@esih.edu", role_name=RoleName.STUDENT)
    await create_user_with_role(db_session, email="prof.res@esih.edu", role_name=RoleName.TEACHER)
    # L'enseignant valide uniquement les ressources de ses cours : il enseigne l'Algorithmique
    prog = Program(code="INFO", label="Sciences Informatiques")
    db_session.add(prog)
    await db_session.flush()
    promo = Promotion(label="L1A", academic_year="2026-2027", program_id=prog.id)
    db_session.add(promo)
    await db_session.flush()
    db_session.add(CourseModule(promotion_id=promo.id, course_code="INF101", course_title="Algorithmique",
                                teacher_name="Prof.Res", start_date=date(2026, 12, 21), total_hours=30,
                                slot="morning", intra_mode="exam"))
    await db_session.commit()
    await create_user_with_role(db_session, email="club.res@esih.edu", role_name=RoleName.CLUB_MANAGER)

    # Un responsable de club (sans rôle étudiant/enseignant) ne peut pas déposer de ressource
    await client.post("/api/v1/auth/login", json={"email": "club.res@esih.edu", "password": "SuperSecret#2027"})
    csrf = {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}
    forbidden = await client.post(
        "/api/v1/resources/link",
        json={"title": "Lien interdit", "course_name": "Algo", "external_url": "https://example.org/doc"},
        headers=csrf,
    )
    assert forbidden.status_code == 403

    # Étudiant : extension dangereuse refusée (.exe -> 400)
    await client.post("/api/v1/auth/login", json={"email": "etu.res@esih.edu", "password": "SuperSecret#2027"})
    csrf = {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}
    bad_ext = await client.post(
        "/api/v1/resources/upload",
        data={"title": "Malware", "course_name": "Securite", "resource_type": "other"},
        files={"file": ("payload.exe", b"MZ...", "application/octet-stream")},
        headers=csrf,
    )
    assert bad_ext.status_code == 400

    # Étudiant : PDF valide -> statut pending en attente de validation
    ok_upload = await client.post(
        "/api/v1/resources/upload",
        data={"title": "Sujet examen 2026", "course_name": "Algorithmique", "resource_type": "exam"},
        files={"file": ("examen2026.pdf", b"%PDF-1.4 sample", "application/pdf")},
        headers=csrf,
    )
    assert ok_upload.status_code == 201
    res_id = ok_upload.json()["id"]
    assert ok_upload.json()["validation_status"] == "pending"

    # Enseignant valide la ressource -> approved + téléchargement sécurisé
    await client.post("/api/v1/auth/login", json={"email": "prof.res@esih.edu", "password": "SuperSecret#2027"})
    csrf = {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}
    validated = await client.patch(
        f"/api/v1/resources/{res_id}/validate",
        json={"status": "approved"},
        headers=csrf,
    )
    assert validated.status_code == 200
    assert validated.json()["validation_status"] == "approved"

    dl = await client.get(f"/api/v1/resources/{res_id}/download")
    assert dl.status_code == 200
    assert dl.headers["x-content-type-options"] == "nosniff"
    assert "attachment" in dl.headers["content-disposition"].lower()


@pytest.mark.asyncio
async def test_clubs_notifications_feedback_and_search(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    _, admin_secret = await create_user_with_role(
        db_session, email="admin.s3@esih.edu", role_name=RoleName.ADMIN, enable_totp=True
    )
    assert admin_secret is not None
    manager, _ = await create_user_with_role(
        db_session, email="resp.aris@esih.edu", role_name=RoleName.CLUB_MANAGER
    )
    await create_user_with_role(
        db_session, email="autre.resp@esih.edu", role_name=RoleName.CLUB_MANAGER
    )
    await create_user_with_role(db_session, email="etu.s3@esih.edu", role_name=RoleName.STUDENT)

    # Admin crée le club ARIS
    await client.post(
        "/api/v1/auth/login",
        json={
            "email": "admin.s3@esih.edu",
            "password": "SuperSecret#2027",
            "totp_code": make_totp_code(admin_secret),
        },
    )
    csrf = {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}
    club_res = await client.post(
        "/api/v1/clubs",
        json={
            "name": "ARIS",
            "slug": "aris",
            "category": "robotique",
            "description": "Artificial Robotics & Innovation Systems à l'ESIH.",
            "manager_id": str(manager.id),
        },
        headers=csrf,
    )
    assert club_res.status_code == 201
    club_id = club_res.json()["id"]

    # Un autre responsable de club ne peut PAS modifier la page d'ARIS (RBAC par objet)
    await client.post("/api/v1/auth/login", json={"email": "autre.resp@esih.edu", "password": "SuperSecret#2027"})
    csrf = {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}
    forbidden_edit = await client.patch(
        f"/api/v1/clubs/{club_id}",
        json={"description": "Tentative de modification non autorisée"},
        headers=csrf,
    )
    assert forbidden_edit.status_code == 403

    # Étudiant demande à rejoindre ARIS + envoie un retour d'expérience + utilise la recherche
    await client.post("/api/v1/auth/login", json={"email": "etu.s3@esih.edu", "password": "SuperSecret#2027"})
    csrf = {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}

    join_res = await client.post(
        f"/api/v1/clubs/{club_id}/join",
        json={"motivation": "Passionné par l'IA et la robotique."},
        headers=csrf,
    )
    assert join_res.status_code == 201
    membership_id = join_res.json()["id"]

    fb = await client.post(
        "/api/v1/users/feedback",
        json={"category": "idea", "message": "Ajouter un filtre par semestre.", "page_url": "/ressources"},
        headers=csrf,
    )
    assert fb.status_code == 201

    search = await client.get("/api/v1/search?q=ARIS")
    assert search.status_code == 200
    assert len(search.json()["clubs"]) == 1

    # Le responsable d'ARIS reçoit la notification et approuve l'adhésion
    await client.post("/api/v1/auth/login", json={"email": "resp.aris@esih.edu", "password": "SuperSecret#2027"})
    notifs = await client.get("/api/v1/notifications")
    assert notifs.status_code == 200
    assert notifs.json()["unread_count"] >= 1

    csrf = {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}
    approved = await client.patch(
        f"/api/v1/clubs/{club_id}/memberships/{membership_id}",
        json={"status": "approved"},
        headers=csrf,
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

