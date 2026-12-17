from __future__ import annotations

from fastapi import APIRouter, Depends, Request, Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.admin.models import Feedback
from app.modules.admin.schemas import FeedbackCreateRequest, FeedbackOut
from app.modules.audit.service import record_audit
from app.modules.auth.dependencies import get_current_user, verify_csrf
from app.modules.auth.router import _clear_auth_cookies, _revoke_all_user_refresh_tokens
from app.modules.auth.schemas import MessageResponse
from app.modules.users.models import Profile, Program, Promotion, User, UserStatus
from app.modules.users.schemas import (
    ProfileUpdateRequest,
    ProgramOut,
    PromotionOut,
    UserProfileOut,
)

router = APIRouter(prefix="/users", tags=["Utilisateurs & Profils"])


def _to_profile_out(user: User) -> UserProfileOut:
    profile = user.profile
    return UserProfileOut(
        id=user.id,
        email=user.email,
        status=user.status,
        roles=user.role_names,
        totp_enabled=user.totp_enabled,
        display_name=profile.display_name if profile else user.email,
        promotion_id=profile.promotion_id if profile else None,
        program_id=profile.program_id if profile else None,
        preferred_language=profile.preferred_language if profile else "fr",
        avatar_path=profile.avatar_path if profile else None,
        notification_preferences=profile.notification_preferences if profile else {},
        created_at=user.created_at,
        last_login_at=user.last_login_at,
    )


@router.get("/programs", response_model=list[ProgramOut])
async def list_programs(db: AsyncSession = Depends(get_db)) -> list[ProgramOut]:
    """Liste des filières disponibles pour le profil."""
    result = await db.execute(select(Program).order_by(Program.label.asc()))
    return [ProgramOut.model_validate(item) for item in result.scalars().all()]


@router.get("/promotions", response_model=list[PromotionOut])
async def list_promotions(db: AsyncSession = Depends(get_db)) -> list[PromotionOut]:
    """Liste des promotions disponibles pour le profil et le ciblage."""
    result = await db.execute(
        select(Promotion).order_by(Promotion.academic_year.desc(), Promotion.label.asc())
    )
    return [PromotionOut.model_validate(item) for item in result.scalars().all()]


@router.get("/me", response_model=UserProfileOut)
async def get_my_profile(current_user: User = Depends(get_current_user)) -> UserProfileOut:
    """Retourne le profil complet de l'utilisateur connecté (F2)."""
    return _to_profile_out(current_user)


@router.patch(
    "/me",
    response_model=UserProfileOut,
    dependencies=[Depends(verify_csrf)],
)
async def update_my_profile(
    payload: ProfileUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> UserProfileOut:
    """Met à jour le profil et les préférences de notification de l'utilisateur connecté."""
    if current_user.profile is None:
        current_user.profile = Profile(user_id=current_user.id, display_name=current_user.email)

    updates = payload.model_dump(exclude_unset=True)
    if "display_name" in updates and updates["display_name"] is not None:
        current_user.profile.display_name = updates["display_name"].strip()
    if "promotion_id" in updates:
        current_user.profile.promotion_id = updates["promotion_id"]
    if "program_id" in updates:
        current_user.profile.program_id = updates["program_id"]
    if "preferred_language" in updates and updates["preferred_language"] is not None:
        current_user.profile.preferred_language = updates["preferred_language"]
    if "notification_preferences" in updates and updates["notification_preferences"] is not None:
        current_user.profile.notification_preferences = updates["notification_preferences"]

    await record_audit(
        db,
        action="users.profile_updated",
        target_type="user",
        actor_id=current_user.id,
        target_id=current_user.id,
        details={"fields": sorted(updates.keys())},
        request=request,
    )
    await db.commit()
    await db.refresh(current_user)
    return _to_profile_out(current_user)


@router.delete(
    "/me",
    response_model=MessageResponse,
    dependencies=[Depends(verify_csrf)],
)
async def deactivate_my_account(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Droit de suppression/désactivation du compte par l'étudiant (Section 4.4)."""
    current_user.status = UserStatus.DISABLED.value
    await _revoke_all_user_refresh_tokens(db, current_user.id)
    await record_audit(
        db,
        action="users.self_deactivated",
        target_type="user",
        actor_id=current_user.id,
        target_id=current_user.id,
        request=request,
    )
    await db.commit()
    _clear_auth_cookies(response)
    return MessageResponse(message="Votre compte a été désactivé et vos sessions ont été révoquées.")


@router.post(
    "/feedback",
    response_model=FeedbackOut,
    status_code=201,
    dependencies=[Depends(verify_csrf)],
)
async def submit_feedback(
    payload: FeedbackCreateRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> FeedbackOut:
    """Bouton « Signaler un problème ou proposer une idée » (F12)."""
    item = Feedback(
        user_id=current_user.id,
        category=payload.category,
        message=payload.message.strip(),
        page_url=payload.page_url.strip(),
    )
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return FeedbackOut.model_validate(item)
