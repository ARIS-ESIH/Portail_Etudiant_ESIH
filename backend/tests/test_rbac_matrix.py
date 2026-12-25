"""Matrice d'autorisations V1, testée rôle par rôle (annexe C, point 5 ; docs/data-model-and-rbac.md §2).

Chaque ligne de la matrice est vérifiée pour les cinq rôles : étudiant, délégué, responsable de club,
enseignant et administrateur. Le contrôle se fait côté serveur, jamais seulement dans l'interface.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.dependencies import CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from app.modules.clubs.models import Club
from app.modules.resources.models import Resource
from app.modules.timetable.models import CourseModule
from app.modules.users.models import Program, Promotion, RoleName
from tests.conftest import create_user_with_role, make_totp_code

PASSWORD = "SuperSecret#2027"
ROLES = [RoleName.STUDENT, RoleName.DELEGATE, RoleName.CLUB_MANAGER, RoleName.TEACHER, RoleName.ADMIN]


@dataclass
class World:
    my_promo: Promotion
    other_promo: Promotion
    my_club: Club
    other_club: Club
    resource_my_course: Resource
    resource_other_course: Resource


async def _build_world(db: AsyncSession, role: RoleName) -> tuple[World, dict[str, str]]:
    """Crée l'utilisateur du rôle testé, ses objets (classe, club, cours) et ceux d'autrui."""
    prog = Program(code="INFO", label="Sciences Informatiques")
    db.add(prog)
    await db.flush()
    my_promo = Promotion(label="L1A", academic_year="2026-2027", program_id=prog.id)
    other_promo = Promotion(label="L2", academic_year="2026-2027", program_id=prog.id)
    db.add_all([my_promo, other_promo])
    await db.flush()

    user, secret = await create_user_with_role(
        db, email="acteur@esih.edu", role_name=role, enable_totp=role == RoleName.ADMIN
    )
    user.profile.display_name = "Prof. Acteur Test"
    user.profile.promotion_id = my_promo.id
    uploader, _ = await create_user_with_role(db, email="auteur@esih.edu", role_name=RoleName.STUDENT)

    my_club = Club(name="CIPHER", slug="cipher", category="tech", description="Club de cybersécurité.",
                   manager_id=user.id)
    other_club = Club(name="ARIS", slug="aris", category="tech", description="Club d'IA et logiciel.")
    db.add_all([my_club, other_club])

    # L'acteur enseigne INF101 ; INF999 est le cours d'un autre enseignant
    courses = (("INF101", "Algorithmique", "Prof. Acteur Test"), ("INF999", "Compilation", "Prof. Autre"))
    for code, title, teacher in courses:
        db.add(CourseModule(promotion_id=my_promo.id, course_code=code, course_title=title, teacher_name=teacher,
                            start_date=date(2026, 12, 21), total_hours=30, slot="morning", intra_mode="exam"))
    res_mine = Resource(title="Support", resource_type="slides", course_name="Algorithmique",
                        external_url="https://example.org/a", uploader_id=uploader.id, validation_status="pending")
    res_other = Resource(title="Support", resource_type="slides", course_name="Compilation",
                         external_url="https://example.org/b", uploader_id=uploader.id, validation_status="pending")
    db.add_all([res_mine, res_other])
    await db.commit()
    return World(my_promo, other_promo, my_club, other_club, res_mine, res_other), {
        "secret": secret or "",
    }


async def _login(client: AsyncClient, role: RoleName, secret: str) -> dict[str, str]:
    body = {"email": "acteur@esih.edu", "password": PASSWORD}
    if role == RoleName.ADMIN:
        body["totp_code"] = make_totp_code(secret)
    response = await client.post("/api/v1/auth/login", json=body)
    assert response.status_code == 200, response.text
    return {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}


def _announcement(scope: str, promos: list[str]) -> dict:
    return {"title": "Annonce test", "content": "Contenu de l'annonce.", "target_scope": scope,
            "target_promotion_ids": promos}


# Résultat attendu par rôle : code HTTP (ou ensemble de codes acceptés)
# Publier : délégué → sa classe ; enseignant → les classes où il enseigne (ici L1A) ; responsable → son club
PUBLISH_OWN_PROMO = {"student": 403, "delegate": 201, "club_manager": 403, "teacher": 201, "admin": 201}
PUBLISH_OTHER_PROMO = {"student": 403, "delegate": 403, "club_manager": 403, "teacher": 403, "admin": 201}
PUBLISH_CLUB = {"student": 403, "delegate": 403, "club_manager": 201, "teacher": 403, "admin": 201}
PUBLISH_GLOBAL = {"student": 403, "delegate": 403, "club_manager": 403, "teacher": 403, "admin": 201}
DEPOSIT = {"student": "pending", "delegate": "pending", "club_manager": 403, "teacher": "approved", "admin": "approved"}
VALIDATE_MY_COURSE = {"student": 403, "delegate": 403, "club_manager": 403, "teacher": 200, "admin": 200}
VALIDATE_OTHER_COURSE = {"student": 403, "delegate": 403, "club_manager": 403, "teacher": 403, "admin": 200}
MANAGE_MY_CLUB = {"student": 403, "delegate": 403, "club_manager": 200, "teacher": 403, "admin": 200}
MANAGE_OTHER_CLUB = {"student": 403, "delegate": 403, "club_manager": 403, "teacher": 403, "admin": 200}
ADMIN_ONLY = {"student": 403, "delegate": 403, "club_manager": 403, "teacher": 403, "admin": 200}


@pytest.mark.asyncio
@pytest.mark.parametrize("role", ROLES, ids=lambda r: r.value)
async def test_rbac_matrix(client: AsyncClient, db_session: AsyncSession, role: RoleName) -> None:
    world, extra = await _build_world(db_session, role)
    csrf = await _login(client, role, extra["secret"])
    r = role.value

    # Publier une annonce : sa classe / une autre classe
    own = await client.post("/api/v1/announcements", json=_announcement("promotions", [str(world.my_promo.id)]),
                            headers=csrf)
    assert own.status_code == PUBLISH_OWN_PROMO[r], f"publier (sa classe) : {own.text}"
    other = await client.post("/api/v1/announcements",
                              json=_announcement("promotions", [str(world.other_promo.id)]), headers=csrf)
    assert other.status_code == PUBLISH_OTHER_PROMO[r], f"publier (autre classe) : {other.text}"
    club = await client.post("/api/v1/announcements", json=_announcement("club", []), headers=csrf)
    assert club.status_code == PUBLISH_CLUB[r], f"publier (club) : {club.text}"
    everyone = await client.post("/api/v1/announcements", json=_announcement("global", []), headers=csrf)
    assert everyone.status_code == PUBLISH_GLOBAL[r], f"publier (toute l'ESIH) : {everyone.text}"

    # Déposer une ressource : refus, en attente de validation, ou publiée directement
    deposit = await client.post(
        "/api/v1/resources/link",
        json={"title": "Lien de cours", "course_name": "Algorithmique", "external_url": "https://example.org/c"},
        headers=csrf,
    )
    expected = DEPOSIT[r]
    if isinstance(expected, int):
        assert deposit.status_code == expected, f"déposer : {deposit.text}"
    else:
        assert deposit.status_code == 201 and deposit.json()["validation_status"] == expected, deposit.text

    # Valider une ressource : de ses cours / d'un autre cours
    mine = await client.patch(f"/api/v1/resources/{world.resource_my_course.id}/validate",
                              json={"status": "approved"}, headers=csrf)
    assert mine.status_code == VALIDATE_MY_COURSE[r], f"valider (son cours) : {mine.text}"
    theirs = await client.patch(f"/api/v1/resources/{world.resource_other_course.id}/validate",
                                json={"status": "approved"}, headers=csrf)
    assert theirs.status_code == VALIDATE_OTHER_COURSE[r], f"valider (autre cours) : {theirs.text}"

    # Gérer une page de club : le sien / celui d'un autre
    club_mine = await client.patch(f"/api/v1/clubs/{world.my_club.id}", json={"category": "securite"}, headers=csrf)
    assert club_mine.status_code == MANAGE_MY_CLUB[r], f"club (le sien) : {club_mine.text}"
    club_other = await client.patch(f"/api/v1/clubs/{world.other_club.id}", json={"category": "ia"}, headers=csrf)
    assert club_other.status_code == MANAGE_OTHER_CLUB[r], f"club (autre) : {club_other.text}"

    # Importer un emploi du temps (CSV) : administration uniquement
    csv = (
        "course_code,course_title,teacher_name,start_date,hours,slot\n"
        "INF102,Programmation,Prof. X,2027-01-04,30,matin\n"
    )
    imported = await client.post(
        "/api/v1/timetable/import-csv",
        data={"promotion_id": str(world.my_promo.id), "replace_existing": "false"},
        files={"file": ("plan.csv", csv.encode(), "text/csv")},
        headers=csrf,
    )
    expected_import = 201 if role == RoleName.ADMIN else 403
    assert imported.status_code == expected_import, f"import CSV : {imported.text}"

    # Gérer comptes et rôles, consulter le journal d'audit : administration uniquement
    assert (await client.get("/api/v1/admin/users")).status_code == ADMIN_ONLY[r]
    assert (await client.get("/api/v1/audit/logs")).status_code == ADMIN_ONLY[r]
