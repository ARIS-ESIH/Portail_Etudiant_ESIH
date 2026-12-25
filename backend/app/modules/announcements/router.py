from __future__ import annotations

import uuid
from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.announcements.models import (
    Announcement,
    AnnouncementScope,
    AnnouncementStatus,
)
from app.modules.announcements.schemas import (
    AnnouncementCreate,
    AnnouncementOut,
    AnnouncementUpdate,
)
from app.modules.audit.service import record_audit
from app.modules.auth.dependencies import get_current_user, require_roles, verify_csrf
from app.modules.clubs.models import Club
from app.modules.timetable.teaching import teaching_of
from app.modules.users.models import Promotion, RoleName, User

router = APIRouter(prefix="/announcements", tags=["Annonces officielles"])

PUBLISHER_ROLES = (RoleName.ADMIN, RoleName.TEACHER, RoleName.CLUB_MANAGER, RoleName.DELEGATE)


async def _check_publish_rights(
    db: AsyncSession, user: User, scope: AnnouncementScope, promo_ids: list[uuid.UUID]
) -> None:
    """Matrice RBAC « Publier une annonce » : délégué → sa classe ; responsable de club → son club ;
    enseignant → les classes où il enseigne. Les rôles se cumulent : une seule règle satisfaite suffit."""
    reasons: list[str] = []
    if user.has_role(RoleName.DELEGATE):
        own = user.profile.promotion_id if user.profile else None
        if own is not None and scope == AnnouncementScope.PROMOTIONS and promo_ids == [own]:
            return
        reasons.append("un délégué publie uniquement pour sa propre classe")
    if user.has_role(RoleName.CLUB_MANAGER):
        manages_club = (
            await db.execute(select(Club.id).where(Club.manager_id == user.id).limit(1))
        ).scalar_one_or_none()
        if manages_club is not None and scope == AnnouncementScope.CLUB:
            return
        reasons.append("un responsable de club publie uniquement des annonces de son club")
    if user.has_role(RoleName.TEACHER):
        taught = (await teaching_of(db, user)).promotion_ids
        if (
            scope in (AnnouncementScope.PROMOTIONS, AnnouncementScope.COURSE)
            and promo_ids
            and set(promo_ids) <= taught
        ):
            return
        reasons.append("un enseignant publie uniquement pour les classes où il enseigne")
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="Publication non autorisée : " + " ; ".join(reasons) + ".",
    )


def _to_out(item: Announcement) -> AnnouncementOut:
    return AnnouncementOut(
        id=item.id,
        title=item.title,
        content=item.content,
        category=item.category,
        target_scope=item.target_scope,
        target_promotion_ids=[p.id for p in item.target_promotions],
        author_id=item.author_id,
        is_pinned=item.is_pinned,
        status=item.status,
        published_at=item.published_at,
        expires_at=item.expires_at,
        attachment_name=item.attachment_name,
        created_at=item.created_at,
    )


@router.get("", response_model=list[AnnouncementOut])
async def list_announcements(
    category: str | None = Query(default=None, max_length=48),
    include_archived: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[AnnouncementOut]:
    """Liste des annonces visibles par l'utilisateur connecté.

    Critère d'acceptation V1 #2 : les annonces ciblées par promotion n'apparaissent
    que pour les promotions concernées (les administrateurs voient tout).
    """
    now = datetime.now(UTC)
    stmt = select(Announcement).order_by(
        Announcement.is_pinned.desc(), Announcement.published_at.desc()
    )

    if category:
        stmt = stmt.where(Announcement.category == category)

    is_admin = current_user.has_role(RoleName.ADMIN)
    if not (is_admin and include_archived):
        stmt = stmt.where(Announcement.status == AnnouncementStatus.PUBLISHED.value)
        stmt = stmt.where(
            or_(Announcement.expires_at.is_(None), Announcement.expires_at >= now)
        )

    rows = list((await db.execute(stmt)).scalars().all())
    if is_admin:
        return [_to_out(row) for row in rows]

    user_promo_id = current_user.profile.promotion_id if current_user.profile else None
    visible: list[AnnouncementOut] = []
    for row in rows:
        if row.target_scope == AnnouncementScope.GLOBAL.value:
            visible.append(_to_out(row))
        elif row.target_scope == AnnouncementScope.PROMOTIONS.value:
            promo_ids = {p.id for p in row.target_promotions}
            if user_promo_id is not None and user_promo_id in promo_ids:
                visible.append(_to_out(row))
        else:
            # CLUB / COURSE : visible si global ou promotion correspondante
            promo_ids = {p.id for p in row.target_promotions}
            if not promo_ids or (user_promo_id is not None and user_promo_id in promo_ids):
                visible.append(_to_out(row))

    return visible


@router.post(
    "",
    response_model=AnnouncementOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf)],
)
async def create_announcement(
    payload: AnnouncementCreate,
    request: Request,
    current_user: User = Depends(require_roles(*PUBLISHER_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> AnnouncementOut:
    """Publie une annonce (F3 + matrice RBAC Section 4.2)."""
    is_admin = current_user.has_role(RoleName.ADMIN)
    target_promo_ids = list(dict.fromkeys(payload.target_promotion_ids))
    if not is_admin:
        await _check_publish_rights(db, current_user, payload.target_scope, target_promo_ids)

    if payload.target_scope == AnnouncementScope.PROMOTIONS and not target_promo_ids:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Sélectionnez au moins une promotion cible.",
        )

    # Seuls les administrateurs peuvent épingler une annonce globale
    is_pinned = payload.is_pinned if is_admin else False

    promotions: list[Promotion] = []
    if target_promo_ids:
        promo_result = await db.execute(select(Promotion).where(Promotion.id.in_(target_promo_ids)))
        promotions = list(promo_result.scalars().all())
        if len(promotions) != len(target_promo_ids):
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Une ou plusieurs promotions cibles sont introuvables.",
            )

    announcement = Announcement(
        title=payload.title.strip(),
        content=payload.content.strip(),
        category=payload.category.strip().lower(),
        target_scope=payload.target_scope.value,
        author_id=current_user.id,
        is_pinned=is_pinned,
        status=AnnouncementStatus.PUBLISHED.value,
        expires_at=payload.expires_at,
        target_promotions=promotions,
    )
    db.add(announcement)
    await db.flush()

    await record_audit(
        db,
        action="announcements.created",
        target_type="announcement",
        actor_id=current_user.id,
        target_id=announcement.id,
        details={
            "scope": announcement.target_scope,
            "promotion_count": len(promotions),
            "is_pinned": announcement.is_pinned,
        },
        request=request,
    )
    await db.commit()
    await db.refresh(announcement)
    return _to_out(announcement)


@router.patch(
    "/{announcement_id}",
    response_model=AnnouncementOut,
    dependencies=[Depends(verify_csrf)],
)
async def update_announcement(
    announcement_id: uuid.UUID,
    payload: AnnouncementUpdate,
    request: Request,
    current_user: User = Depends(require_roles(*PUBLISHER_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> AnnouncementOut:
    """Modifie ou archive une annonce (auteur ou administrateur)."""
    result = await db.execute(select(Announcement).where(Announcement.id == announcement_id))
    announcement = result.scalar_one_or_none()
    if announcement is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Annonce introuvable.")

    is_admin = current_user.has_role(RoleName.ADMIN)
    if not is_admin and announcement.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Vous ne pouvez modifier que vos propres annonces.",
        )

    updates = payload.model_dump(exclude_unset=True)
    if "title" in updates and updates["title"] is not None:
        announcement.title = updates["title"].strip()
    if "content" in updates and updates["content"] is not None:
        announcement.content = updates["content"].strip()
    if "category" in updates and updates["category"] is not None:
        announcement.category = updates["category"].strip().lower()
    if "is_pinned" in updates and updates["is_pinned"] is not None and is_admin:
        announcement.is_pinned = updates["is_pinned"]
    if "status" in updates and updates["status"] is not None:
        announcement.status = updates["status"].value
    if "expires_at" in updates:
        announcement.expires_at = updates["expires_at"]

    await record_audit(
        db,
        action="announcements.updated",
        target_type="announcement",
        actor_id=current_user.id,
        target_id=announcement.id,
        details={"fields": sorted(updates.keys())},
        request=request,
    )
    await db.commit()
    await db.refresh(announcement)
    return _to_out(announcement)


@router.delete(
    "/{announcement_id}",
    response_model=AnnouncementOut,
    dependencies=[Depends(verify_csrf)],
)
async def archive_announcement(
    announcement_id: uuid.UUID,
    request: Request,
    current_user: User = Depends(require_roles(*PUBLISHER_ROLES)),
    db: AsyncSession = Depends(get_db),
) -> AnnouncementOut:
    """Retrait/archivage en un clic (modération & traçabilité — Section 4.3)."""
    result = await db.execute(select(Announcement).where(Announcement.id == announcement_id))
    announcement = result.scalar_one_or_none()
    if announcement is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Annonce introuvable.")

    if not current_user.has_role(RoleName.ADMIN) and announcement.author_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Droits insuffisants pour archiver cette annonce.",
        )

    announcement.status = AnnouncementStatus.ARCHIVED.value
    await record_audit(
        db,
        action="announcements.archived",
        target_type="announcement",
        actor_id=current_user.id,
        target_id=announcement.id,
        request=request,
    )
    await db.commit()
    await db.refresh(announcement)
    return _to_out(announcement)
