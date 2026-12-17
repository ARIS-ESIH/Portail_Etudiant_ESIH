from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.auth.dependencies import get_current_user, verify_csrf
from app.modules.auth.schemas import MessageResponse
from app.modules.notifications.models import Notification
from app.modules.notifications.schemas import NotificationListResponse, NotificationOut
from app.modules.users.models import User

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("", response_model=NotificationListResponse)
async def list_my_notifications(
    unread_only: bool = Query(default=False),
    limit: int = Query(default=50, ge=1, le=100),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationListResponse:
    """Centre de notifications de l'utilisateur connecté (F8)."""
    unread_count = int(
        (
            await db.execute(
                select(func.count())
                .select_from(Notification)
                .where(
                    Notification.recipient_id == current_user.id,
                    Notification.is_read.is_(False),
                )
            )
        ).scalar_one()
    )

    stmt = (
        select(Notification)
        .where(Notification.recipient_id == current_user.id)
        .order_by(Notification.created_at.desc())
        .limit(limit)
    )
    if unread_only:
        stmt = stmt.where(Notification.is_read.is_(False))

    rows = (await db.execute(stmt)).scalars().all()
    return NotificationListResponse(
        unread_count=unread_count,
        items=[NotificationOut.model_validate(row) for row in rows],
    )


@router.patch(
    "/{notification_id}/read",
    response_model=NotificationOut,
    dependencies=[Depends(verify_csrf)],
)
async def mark_notification_read(
    notification_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> NotificationOut:
    notif = (
        await db.execute(
            select(Notification).where(
                Notification.id == notification_id,
                Notification.recipient_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if notif is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Notification introuvable.")

    notif.is_read = True
    await db.commit()
    await db.refresh(notif)
    return NotificationOut.model_validate(notif)


@router.post(
    "/read-all",
    response_model=MessageResponse,
    dependencies=[Depends(verify_csrf)],
)
async def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    await db.execute(
        update(Notification)
        .where(Notification.recipient_id == current_user.id, Notification.is_read.is_(False))
        .values(is_read=True)
    )
    await db.commit()
    return MessageResponse(message="Toutes les notifications ont été marquées comme lues.")
