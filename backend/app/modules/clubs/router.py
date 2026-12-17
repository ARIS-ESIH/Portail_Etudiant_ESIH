from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.audit.service import record_audit
from app.modules.auth.dependencies import get_current_user, require_roles, verify_csrf
from app.modules.clubs.models import Club, ClubMembership, MembershipStatus
from app.modules.clubs.schemas import (
    ClubCreate,
    ClubJoinRequest,
    ClubMembershipOut,
    ClubOut,
    ClubUpdate,
    MembershipDecisionRequest,
)
from app.modules.notifications.models import Notification
from app.modules.users.models import RoleName, User

router = APIRouter(prefix="/clubs", tags=["Clubs & Activités"])


def _can_manage_club(user: User, club: Club) -> bool:
    if user.has_role(RoleName.ADMIN):
        return True
    return user.has_role(RoleName.CLUB_MANAGER) and club.manager_id == user.id


@router.get("", response_model=list[ClubOut])
async def list_clubs(
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ClubOut]:
    """Annuaire des clubs actifs de l'ESIH (F7)."""
    rows = (
        await db.execute(select(Club).where(Club.is_active.is_(True)).order_by(Club.name.asc()))
    ).scalars().all()
    return [ClubOut.model_validate(row) for row in rows]


@router.get("/{slug}", response_model=ClubOut)
async def get_club(
    slug: str,
    _user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClubOut:
    club = (await db.execute(select(Club).where(Club.slug == slug))).scalar_one_or_none()
    if club is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Club introuvable.")
    return ClubOut.model_validate(club)


@router.post(
    "",
    response_model=ClubOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf)],
)
async def create_club(
    payload: ClubCreate,
    request: Request,
    admin_user: User = Depends(require_roles(RoleName.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> ClubOut:
    existing = (
        await db.execute(select(Club).where((Club.slug == payload.slug) | (Club.name == payload.name)))
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Ce club existe déjà.")

    club = Club(
        name=payload.name.strip(),
        slug=payload.slug.strip().lower(),
        category=payload.category.strip().lower(),
        description=payload.description.strip(),
        manager_id=payload.manager_id,
    )
    db.add(club)
    await db.flush()

    await record_audit(
        db,
        action="clubs.created",
        target_type="club",
        actor_id=admin_user.id,
        target_id=club.id,
        details={"slug": club.slug},
        request=request,
    )
    await db.commit()
    await db.refresh(club)
    return ClubOut.model_validate(club)


@router.patch(
    "/{club_id}",
    response_model=ClubOut,
    dependencies=[Depends(verify_csrf)],
)
async def update_club(
    club_id: uuid.UUID,
    payload: ClubUpdate,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClubOut:
    """Met à jour la page d'un club (responsable de CE club ou admin — Section 4.2)."""
    club = (await db.execute(select(Club).where(Club.id == club_id))).scalar_one_or_none()
    if club is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Club introuvable.")
    if not _can_manage_club(current_user, club):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Seul le responsable de ce club ou un administrateur peut modifier cette page.",
        )

    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        if value is not None:
            setattr(club, field, value.strip() if isinstance(value, str) else value)

    await record_audit(
        db,
        action="clubs.updated",
        target_type="club",
        actor_id=current_user.id,
        target_id=club.id,
        details={"fields": sorted(updates.keys())},
        request=request,
    )
    await db.commit()
    await db.refresh(club)
    return ClubOut.model_validate(club)


@router.post(
    "/{club_id}/join",
    response_model=ClubMembershipOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf)],
)
async def request_club_membership(
    club_id: uuid.UUID,
    payload: ClubJoinRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClubMembershipOut:
    """Envoie une demande d'adhésion à un club (F7)."""
    club = (await db.execute(select(Club).where(Club.id == club_id, Club.is_active.is_(True)))).scalar_one_or_none()
    if club is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Club introuvable.")

    existing = (
        await db.execute(
            select(ClubMembership).where(
                ClubMembership.club_id == club_id,
                ClubMembership.user_id == current_user.id,
            )
        )
    ).scalar_one_or_none()
    if existing is not None:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Vous avez déjà envoyé une demande pour ce club.",
        )

    membership = ClubMembership(
        club_id=club_id,
        user_id=current_user.id,
        motivation=payload.motivation.strip(),
        status=MembershipStatus.PENDING.value,
    )
    db.add(membership)

    if club.manager_id:
        db.add(
            Notification(
                recipient_id=club.manager_id,
                notification_type="club_membership",
                title=f"Nouvelle demande d'adhésion — {club.name}",
                body=f"Un étudiant souhaite rejoindre {club.name}.",
                link="/clubs",
            )
        )

    await db.commit()
    await db.refresh(membership)
    return ClubMembershipOut.model_validate(membership)


@router.get("/{club_id}/memberships", response_model=list[ClubMembershipOut])
async def list_club_memberships(
    club_id: uuid.UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> list[ClubMembershipOut]:
    club = (await db.execute(select(Club).where(Club.id == club_id))).scalar_one_or_none()
    if club is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Club introuvable.")
    if not _can_manage_club(current_user, club):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Droits insuffisants.")

    rows = (
        await db.execute(
            select(ClubMembership)
            .where(ClubMembership.club_id == club_id)
            .order_by(ClubMembership.created_at.desc())
        )
    ).scalars().all()
    return [ClubMembershipOut.model_validate(row) for row in rows]


@router.patch(
    "/{club_id}/memberships/{membership_id}",
    response_model=ClubMembershipOut,
    dependencies=[Depends(verify_csrf)],
)
async def decide_club_membership(
    club_id: uuid.UUID,
    membership_id: uuid.UUID,
    payload: MembershipDecisionRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> ClubMembershipOut:
    club = (await db.execute(select(Club).where(Club.id == club_id))).scalar_one_or_none()
    if club is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Club introuvable.")
    if not _can_manage_club(current_user, club):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Droits insuffisants.")

    membership = (
        await db.execute(
            select(ClubMembership).where(
                ClubMembership.id == membership_id, ClubMembership.club_id == club_id
            )
        )
    ).scalar_one_or_none()
    if membership is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Demande introuvable.")

    membership.status = payload.status.value
    db.add(
        Notification(
            recipient_id=membership.user_id,
            notification_type="club_membership",
            title=f"Adhésion à {club.name}",
            body=f"Votre demande d'adhésion est désormais : {payload.status.value}.",
            link="/clubs",
        )
    )
    await record_audit(
        db,
        action="clubs.membership_decided",
        target_type="club_membership",
        actor_id=current_user.id,
        target_id=membership.id,
        details={"club_id": str(club_id), "status": payload.status.value},
        request=request,
    )
    await db.commit()
    await db.refresh(membership)
    return ClubMembershipOut.model_validate(membership)
