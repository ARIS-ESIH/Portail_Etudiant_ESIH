"""Génère des données fictives de démonstration pour l'environnement local (Section 3.4)."""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime, time, timedelta

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import AsyncSessionLocal
from app.modules.announcements.models import Announcement, AnnouncementScope
from app.modules.clubs.models import Club
from app.modules.events.models import Event, EventCategory, OrganizerType
from app.modules.resources.models import Resource, ResourceType, ValidationStatus
from app.modules.timetable.models import TimetableEntry
from app.modules.users.models import Profile, Program, Promotion, Role, RoleName, User, UserStatus


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        existing = (
            await db.execute(select(User).where(User.email == "etudiant@esih.edu"))
        ).scalar_one_or_none()
        if existing is not None:
            print("Données de démonstration déjà présentes.")
            return

        # S'assurer que les 5 rôles existent
        roles_map: dict[str, Role] = {}
        for r in RoleName:
            role = (await db.execute(select(Role).where(Role.name == r.value))).scalar_one_or_none()
            if role is None:
                role = Role(name=r.value, description=r.value)
                db.add(role)
                await db.flush()
            roles_map[r.value] = role

        prog = Program(code="INFO", label="Sciences Informatiques")
        db.add(prog)
        await db.flush()

        promo_l1 = Promotion(label="L1 Informatique", academic_year="2026-2027", program_id=prog.id)
        promo_l2 = Promotion(label="L2 Informatique", academic_year="2026-2027", program_id=prog.id)
        db.add_all([promo_l1, promo_l2])
        await db.flush()

        student = User(
            email="etudiant@esih.edu",
            password_hash=hash_password("PortailESIH#2027"),
            status=UserStatus.ACTIVE.value,
            roles=[roles_map[RoleName.STUDENT.value]],
        )
        student.profile = Profile(
            display_name="Jean-Baptiste Demo",
            program_id=prog.id,
            promotion_id=promo_l1.id,
        )

        teacher = User(
            email="enseignant@esih.edu",
            password_hash=hash_password("PortailESIH#2027"),
            status=UserStatus.ACTIVE.value,
            roles=[roles_map[RoleName.TEACHER.value]],
        )
        teacher.profile = Profile(display_name="Prof. Marie Joseph", program_id=prog.id)

        db.add_all([student, teacher])
        await db.flush()

        now = datetime.now(UTC)
        db.add_all(
            [
                Announcement(
                    title="Bienvenue sur le Portail Étudiant ESIH (V1)",
                    content=(
                        "Retrouvez désormais vos emplois du temps, annonces officielles, "
                        "examens, ressources et clubs au même endroit."
                    ),
                    category="general",
                    target_scope=AnnouncementScope.GLOBAL.value,
                    author_id=teacher.id,
                    is_pinned=True,
                ),
                Announcement(
                    title="TP Algorithmique — L1 Informatique",
                    content="Le laboratoire de jeudi est déplacé en Salle Labo 2. Pensez à apporter vos supports.",
                    category="academique",
                    target_scope=AnnouncementScope.PROMOTIONS.value,
                    author_id=teacher.id,
                    target_promotions=[promo_l1],
                ),
            ]
        )

        db.add_all(
            [
                TimetableEntry(
                    course_code="INF101",
                    course_title="Algorithmique et Structures de Données",
                    teacher_name="Prof. Marie Joseph",
                    room="Salle A1",
                    day_of_week=1,
                    start_time=time(8, 30),
                    end_time=time(10, 30),
                    promotion_id=promo_l1.id,
                ),
                TimetableEntry(
                    course_code="MAT102",
                    course_title="Mathématiques Discrètes",
                    teacher_name="Prof. Luc Pierre",
                    room="Salle B2",
                    day_of_week=2,
                    start_time=time(10, 45),
                    end_time=time(12, 45),
                    promotion_id=promo_l1.id,
                ),
                TimetableEntry(
                    course_code="SYS104",
                    course_title="Architecture des Ordinateurs",
                    teacher_name="Prof. Claire Denis",
                    room="Labo 2",
                    day_of_week=4,
                    start_time=time(13, 30),
                    end_time=time(15, 30),
                    promotion_id=promo_l1.id,
                    change_note="Déplacé en Labo 2 cette semaine",
                ),
            ]
        )

        db.add_all(
            [
                Event(
                    title="Examen partiel d'Algorithmique",
                    description="Chapitres 1 à 4 — calculatrice non autorisée.",
                    category=EventCategory.EXAM.value,
                    location="Amphithéâtre ESIH",
                    starts_at=now + timedelta(days=5),
                    ends_at=now + timedelta(days=5, hours=2),
                    organizer_type=OrganizerType.SCHOOL.value,
                    organizer_name="ESIH",
                    promotion_id=promo_l1.id,
                    created_by=teacher.id,
                ),
                Event(
                    title="Atelier Robotique & IA — Club ARIS",
                    description="Découverte des projets Software & AI de la promotion.",
                    category=EventCategory.CLUB_EVENT.value,
                    location="Salle Innovation",
                    starts_at=now + timedelta(days=9),
                    ends_at=now + timedelta(days=9, hours=3),
                    organizer_type=OrganizerType.CLUB.value,
                    organizer_name="Club ARIS",
                    created_by=teacher.id,
                ),
            ]
        )

        db.add_all(
            [
                Club(
                    name="ARIS — Artificial Robotics & Innovation Systems",
                    slug="aris",
                    category="robotique & ia",
                    description="Club d'innovation, robotique, logiciel et intelligence artificielle de l'ESIH.",
                    manager_id=teacher.id,
                ),
                Club(
                    name="Club Cybersécurité ESIH",
                    slug="cybersecurite",
                    category="securite",
                    description="Ateliers CTF, bonnes pratiques de sécurité applicative et défense réseau.",
                    manager_id=teacher.id,
                ),
            ]
        )

        db.add(
            Resource(
                title="Guide complet Python & FastAPI",
                resource_type=ResourceType.LINK.value,
                course_name="Algorithmique",
                promotion_id=promo_l1.id,
                external_url="https://fastapi.tiangolo.com/fr/",
                uploader_id=teacher.id,
                validation_status=ValidationStatus.APPROVED.value,
                validated_by=teacher.id,
            )
        )

        await db.commit()
        print("Données de démonstration créées avec succès.")


if __name__ == "__main__":
    asyncio.run(seed())

