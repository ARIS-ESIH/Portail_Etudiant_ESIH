"""Génère des données fictives de démonstration pour l'environnement local (Section 3.4)."""

from __future__ import annotations

import asyncio
from datetime import UTC, date, datetime, timedelta

from sqlalchemy import select

from app.core.security import hash_password
from app.db.session import AsyncSessionLocal
from app.modules.announcements.models import Announcement, AnnouncementScope
from app.modules.clubs.models import Club
from app.modules.events.models import Event, EventCategory, OrganizerType
from app.modules.resources.models import Resource, ResourceType, ValidationStatus
from app.modules.timetable.models import CourseModule, IntraMode, ModuleSlot
from app.modules.users.models import Profile, Program, Promotion, Role, RoleName, User, UserStatus

CIPHER_NAME = "CIPHER — Cybersecurity Initiative for Protection, Hacking, Education & Research"


async def rename_legacy_club(db) -> None:
    """Bases locales créées avant le renommage : « Club Cybersécurité ESIH » devient CIPHER."""
    club = (await db.execute(select(Club).where(Club.slug == "cybersecurite"))).scalar_one_or_none()
    if club is not None:
        club.name = CIPHER_NAME
        club.slug = "cipher"
        club.category = "cybersécurité"
        await db.commit()
        print("Club renommé en CIPHER.")


# Classes ESIH (filière Informatique) et salle attitrée de chacune
CLASS_ROOMS = {
    "L1A": "Salle 101",
    "L1B": "Salle 102",
    "L2": "Salle 201",
    "L3": "Salle 301",
    "L4 (Master 1)": "Salle 401",
}
LEGACY_LABELS = {"L1 Informatique": "L1A", "L2 Informatique": "L2"}


async def ensure_classes(db, prog: Program) -> dict[str, Promotion]:
    existing = (await db.execute(select(Promotion).where(Promotion.program_id == prog.id))).scalars().all()
    by_label: dict[str, Promotion] = {}
    for promo in existing:
        promo.label = LEGACY_LABELS.get(promo.label, promo.label)
        by_label[promo.label] = promo
    for label, room in CLASS_ROOMS.items():
        promo = by_label.get(label)
        if promo is None:
            promo = Promotion(label=label, academic_year="2026-2027", program_id=prog.id)
            db.add(promo)
            by_label[label] = promo
        promo.room = promo.room or room
    await db.flush()
    return by_label


def _monday(d: date) -> date:
    return d - timedelta(days=d.isoweekday() - 1)


async def seed_timetable(db) -> None:
    """Planning intensif de démonstration, positionné autour de la date du jour."""
    if (await db.execute(select(CourseModule).limit(1))).scalar_one_or_none() is not None:
        print("Planning intensif déjà présent.")
        return
    prog = (await db.execute(select(Program).where(Program.code == "INFO"))).scalar_one()
    promos = await ensure_classes(db, prog)
    this_monday = _monday(datetime.now(UTC).date())
    block1 = this_monday if datetime.now(UTC).date().isoweekday() <= 5 else this_monday + timedelta(weeks=1)
    morning, midday = ModuleSlot.MORNING.value, ModuleSlot.MIDDAY.value
    homework = IntraMode.HOMEWORK.value

    plan = {
        "L1A": [
            ("INF101", "Algorithmique et Structures de Données", "Prof. Marie Joseph", 0, 30, morning, None, None),
            ("MAT101", "Mathématiques Discrètes", "Prof. Luc Pierre", 0, 30, midday, homework,
             "Séance du jeudi assurée par Prof. Claire Denis"),
            ("INF102", "Programmation en C", "Prof. Claire Denis", 2, 60, morning, None, None),
            ("ANG101", "Anglais Technique", "Prof. Sarah Michel", 2, 30, midday, homework, None),
            ("SYS101", "Architecture des Ordinateurs", "Prof. Paul Étienne", 4, 30, midday, None, None),
        ],
        "L1B": [
            ("MAT101", "Mathématiques Discrètes", "Prof. Luc Pierre", 0, 30, morning, homework, None),
            ("INF101", "Algorithmique et Structures de Données", "Prof. Jean Valcin", 0, 30, midday, None, None),
        ],
        "L2": [
            ("INF201", "Bases de Données", "Prof. Rose Augustin", 0, 60, morning, None, None),
            ("INF202", "Réseaux Informatiques", "Prof. Marc Desir", 0, 30, midday, None, None),
        ],
        "L3": [
            ("INF301", "Génie Logiciel", "Prof. Nadia Hyppolite", 0, 30, morning, homework, None),
            ("INF302", "Intelligence Artificielle", "Prof. Ralph Noël", 0, 30, midday, None, None),
        ],
        "L4 (Master 1)": [
            ("INF401", "Sécurité des Systèmes", "Prof. Kervens Jean", 0, 60, morning, None, None),
            ("INF402", "Gestion de Projets", "Prof. Myriam Paul", 0, 30, midday, homework, None),
        ],
    }
    for label, rows in plan.items():
        for code, title, teacher, week_offset, hours, slot, intra, note in rows:
            db.add(
                CourseModule(
                    promotion_id=promos[label].id,
                    course_code=code,
                    course_title=title,
                    teacher_name=teacher,
                    start_date=block1 + timedelta(weeks=week_offset),
                    total_hours=hours,
                    slot=slot,
                    intra_mode=intra or IntraMode.EXAM.value,
                    change_note=note,
                )
            )
    await db.commit()
    print("Planning intensif de démonstration créé.")


async def seed() -> None:
    async with AsyncSessionLocal() as db:
        existing = (
            await db.execute(select(User).where(User.email == "etudiant@esih.edu"))
        ).scalar_one_or_none()
        if existing is not None:
            print("Données de démonstration déjà présentes.")
            await rename_legacy_club(db)
            await seed_timetable(db)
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

        promos = await ensure_classes(db, prog)
        promo_l1 = promos["L1A"]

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
                Event(
                    title="Séance d'orientation L1",
                    description="Présentation du fonctionnement intensif, des intras et des journées de finaux.",
                    category=EventCategory.SCHOOL_EVENT.value,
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
                    name=CIPHER_NAME,
                    slug="cipher",
                    category="cybersécurité",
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
        await seed_timetable(db)
        print("Données de démonstration créées avec succès.")


if __name__ == "__main__":
    asyncio.run(seed())

