from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request, Response, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.audit.service import record_audit
from app.modules.auth.dependencies import get_current_user, require_roles, verify_csrf
from app.modules.events.models import Event
from app.modules.events.schemas import EventCreate, EventOut
from app.modules.users.models import RoleName, User

router = APIRouter(prefix="/events", tags=["Calendrier & Événements"])

EVENT_CREATOR_ROLES = (RoleName.ADMIN, RoleName.TEACHER, RoleName.CLUB_MANAGER, RoleName.DELEGATE)


def _ical_escape(value: str) -> str:
    return (
        value.replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\r\n", "\\n")
        .replace("\n", "\\n")
    )


def _ical_dt(dt: datetime) -> str:
    aware = dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)
    return aware.strftime("%Y%m%dT%H%M%SZ")


@router.get("", response_model=list[EventOut])
async def list_events(
    from_date: datetime | None = Query(default=None),
    to_date: datetime | None = Query(default=None),
    category: str | None = Query(default=None, max_length=32),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[EventOut]:
    """Liste des événements du calendrier (examens, échéances, école et clubs — F4)."""
    stmt = select(Event).order_by(Event.starts_at.asc())
    if from_date is not None:
        stmt = stmt.where(Event.ends_at >= from_date)
    if to_date is not None:
        stmt = stmt.where(Event.starts_at <= to_date)
    if category:
        stmt = stmt.where(Event.category == category)

    if not current_user.has_role(RoleName.ADMIN):
        user_promo_id = current_user.profile.promotion_id if current_user.profile else None
        if user_promo_id is not None:
            stmt = stmt.where(
                or_(Event.promotion_id.is_(None), Event.promotion_id == user_promo_id)
            )
        else:
            stmt = stmt.where(Event.promotion_id.is_(None))

    rows = (await db.execute(stmt)).scalars().all()
    return [EventOut.model_validate(row) for row in rows]


@router.get("/ical")
async def export_events_ical(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> Response:
    """Export iCal (.ics) conforme RFC 5545 des événements visibles par l'étudiant (F4)."""
    events = await list_events(
        from_date=None,
        to_date=None,
        category=None,
        current_user=current_user,
        db=db,
    )
    now_stamp = _ical_dt(datetime.now(UTC))

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//ARIS ESIH//Portail Etudiant V1//FR",
        "CALSCALE:GREGORIAN",
        "X-WR-CALNAME:Calendrier ESIH",
    ]
    for ev in events:
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{ev.id}@portail.esih.edu",
                f"DTSTAMP:{now_stamp}",
                f"DTSTART:{_ical_dt(ev.starts_at)}",
                f"DTEND:{_ical_dt(ev.ends_at)}",
                f"SUMMARY:{_ical_escape(ev.title)}",
                f"DESCRIPTION:{_ical_escape(ev.description)}",
                f"LOCATION:{_ical_escape(ev.location)}",
                "END:VEVENT",
            ]
        )
    lines.append("END:VCALENDAR")
    content = "\r\n".join(lines) + "\r\n"

    return Response(
        content=content,
        media_type="text/calendar; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="calendrier-esih.ics"'},
    )


@router.post(
    "",
    response_model=EventOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf)],
)
async def create_event(
    payload: EventCreate,
    request: Request,
    current_user: User = Depends(require_roles(*EVENT_CREATOR_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> EventOut:
    """Crée un événement académique ou de club."""
    event = Event(
        title=payload.title.strip(),
        description=payload.description.strip(),
        category=payload.category.value,
        location=payload.location.strip(),
        starts_at=payload.starts_at,
        ends_at=payload.ends_at,
        organizer_type=payload.organizer_type.value,
        organizer_name=payload.organizer_name.strip(),
        promotion_id=payload.promotion_id,
        created_by=current_user.id,
    )
    db.add(event)
    await db.flush()

    await record_audit(
        db,
        action="events.created",
        target_type="event",
        actor_id=current_user.id,
        target_id=event.id,
        details={"category": event.category},
        request=request,
    )
    await db.commit()
    await db.refresh(event)
    return EventOut.model_validate(event)


@router.delete(
    "/{event_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(verify_csrf)],
)
async def delete_event(
    event_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_roles(*EVENT_CREATOR_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> None:
    result = await db.execute(select(Event).where(Event.id == event_id))
    event = result.scalar_one_or_none()
    if event is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Événement introuvable.")

    if not current_user.has_role(RoleName.ADMIN) and event.created_by != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Droits insuffisants pour supprimer cet événement.",
        )

    await db.delete(event)
    await record_audit(
        db,
        action="events.deleted",
        target_type="event",
        actor_id=current_user.id,
        target_id=event_id,
        request=request,
    )
    await db.commit()
