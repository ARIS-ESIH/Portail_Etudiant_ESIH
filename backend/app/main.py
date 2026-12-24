from fastapi import APIRouter, Depends, FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.db.session import get_db
from app.modules.admin.router import router as admin_router
from app.modules.announcements.models import Announcement, AnnouncementScope, AnnouncementStatus
from app.modules.announcements.router import router as announcements_router
from app.modules.assistant.router import router as assistant_router
from app.modules.audit.router import router as audit_router
from app.modules.auth.dependencies import get_current_user
from app.modules.auth.router import router as auth_router
from app.modules.clubs.models import Club
from app.modules.clubs.router import router as clubs_router
from app.modules.events.models import Event
from app.modules.events.router import router as events_router
from app.modules.notifications.router import router as notifications_router
from app.modules.resources.models import Resource, ValidationStatus
from app.modules.resources.router import router as resources_router
from app.modules.timetable import service as timetable_service
from app.modules.timetable.models import CourseModule
from app.modules.timetable.router import router as timetable_router
from app.modules.users.models import Promotion, RoleName, User
from app.modules.users.router import router as users_router

settings = get_settings()

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="API du Portail Étudiant ESIH — ARIS Software & AI (V1)",
    openapi_url=f"{settings.api_v1_prefix}/openapi.json",
    docs_url=f"{settings.api_v1_prefix}/docs",
    redoc_url=f"{settings.api_v1_prefix}/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

api_v1_router = APIRouter(prefix=settings.api_v1_prefix)


@api_v1_router.get("/health", tags=["Système"])
async def health_check() -> dict[str, str]:
    """Route de santé vérifiant que l'API répond correctement."""
    return {
        "status": "ok",
        "service": "aris-portail-etudiant-api",
        "version": "0.1.0",
        "environment": settings.environment,
    }


@api_v1_router.get("/search", tags=["Recherche"])
async def global_search(
    q: str = Query(..., min_length=2, max_length=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> dict[str, list[dict[str, str]]]:
    """Recherche simple dans les annonces, événements, ressources validées et clubs (F9)."""
    pattern = f"%{q.strip()}%"
    user_promo_id = current_user.profile.promotion_id if current_user.profile else None
    is_admin = current_user.has_role(RoleName.ADMIN)

    ann_rows = (
        await db.execute(
            select(Announcement)
            .where(
                Announcement.status == AnnouncementStatus.PUBLISHED.value,
                or_(Announcement.title.ilike(pattern), Announcement.content.ilike(pattern)),
            )
            .limit(15)
        )
    ).scalars().all()
    announcements = []
    for row in ann_rows:
        promo_ids = {p.id for p in row.target_promotions}
        if (
            is_admin
            or row.target_scope == AnnouncementScope.GLOBAL.value
            or (user_promo_id is not None and user_promo_id in promo_ids)
        ):
            announcements.append(
                {
                    "id": str(row.id),
                    "title": row.title,
                    "category": row.category,
                    "published_at": row.published_at.isoformat(),
                }
            )

    ev_rows = (
        await db.execute(
            select(Event)
            .where(or_(Event.title.ilike(pattern), Event.description.ilike(pattern)))
            .limit(10)
        )
    ).scalars().all()
    events = [
        {
            "id": str(e.id),
            "title": e.title,
            "location": e.location,
            "category": e.category,
            "starts_at": e.starts_at.isoformat(),
        }
        for e in ev_rows
        if is_admin or e.promotion_id is None or e.promotion_id == user_promo_id
    ]

    tt_stmt = (
        select(CourseModule, Promotion)
        .join(Promotion, Promotion.id == CourseModule.promotion_id)
        .where(
            or_(
                CourseModule.course_title.ilike(pattern),
                CourseModule.course_code.ilike(pattern),
                CourseModule.teacher_name.ilike(pattern),
            )
        )
        .order_by(CourseModule.start_date.desc())
    )
    if not is_admin:
        tt_stmt = tt_stmt.where(CourseModule.promotion_id == user_promo_id)
    tt_rows = (await db.execute(tt_stmt.limit(10))).all()
    courses = [
        {
            "id": str(c.id),
            "course_code": c.course_code,
            "course_title": c.course_title,
            "teacher_name": c.teacher_name,
            "room": p.room or "",
            "promotion_label": p.label,
            "slot_label": timetable_service.SLOT_LABELS.get(c.slot, c.slot),
            "start_date": c.start_date.isoformat(),
            "end_date": timetable_service.end_date(c).isoformat(),
            "total_hours": str(c.total_hours),
        }
        for c, p in tt_rows
    ]

    res_rows = (
        await db.execute(
            select(Resource)
            .where(
                Resource.validation_status == ValidationStatus.APPROVED.value,
                or_(Resource.title.ilike(pattern), Resource.course_name.ilike(pattern)),
            )
            .limit(10)
        )
    ).scalars().all()
    resources = [
        {
            "id": str(r.id),
            "title": r.title,
            "course_name": r.course_name,
            "resource_type": r.resource_type,
        }
        for r in res_rows
    ]

    club_rows = (
        await db.execute(
            select(Club)
            .where(
                Club.is_active.is_(True),
                or_(Club.name.ilike(pattern), Club.description.ilike(pattern)),
            )
            .limit(10)
        )
    ).scalars().all()
    clubs = [
        {"id": str(c.id), "name": c.name, "slug": c.slug, "category": c.category}
        for c in club_rows
    ]

    return {
        "announcements": announcements,
        "courses": courses,
        "events": events,
        "resources": resources,
        "clubs": clubs,
    }


api_v1_router.include_router(auth_router)
api_v1_router.include_router(users_router)
api_v1_router.include_router(announcements_router)
api_v1_router.include_router(assistant_router)
api_v1_router.include_router(events_router)
api_v1_router.include_router(timetable_router)
api_v1_router.include_router(resources_router)
api_v1_router.include_router(clubs_router)
api_v1_router.include_router(notifications_router)
api_v1_router.include_router(admin_router)
api_v1_router.include_router(audit_router)

app.include_router(api_v1_router)

