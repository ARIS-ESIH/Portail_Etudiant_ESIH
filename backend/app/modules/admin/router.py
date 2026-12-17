from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.admin.models import Feedback
from app.modules.admin.schemas import (
    AdminUserOut,
    CreateProgramRequest,
    CreatePromotionRequest,
    FeedbackOut,
    FeedbackStatusUpdateRequest,
    UpdateUserRolesRequest,
    UpdateUserStatusRequest,
)
from app.modules.audit.service import record_audit
from app.modules.auth.dependencies import require_roles, verify_csrf
from app.modules.auth.router import _revoke_all_user_refresh_tokens
from app.modules.users.models import Program, Promotion, Role, RoleName, User, UserStatus
from app.modules.users.schemas import ProgramOut, PromotionOut

router = APIRouter(prefix="/admin", tags=["Administration"])

AdminOnly = Depends(require_roles(RoleName.ADMIN))


def _to_admin_user_out(user: User) -> AdminUserOut:
    return AdminUserOut(
        id=user.id,
        email=user.email,
        display_name=user.profile.display_name if user.profile else user.email,
        status=user.status,
        roles=user.role_names,
        totp_enabled=user.totp_enabled,
        created_at=user.created_at,
        last_login_at=user.last_login_at,
    )


@router.get("/users", response_model=list[AdminUserOut])
async def list_users(
    _admin: User = AdminOnly,
    db: AsyncSession = Depends(get_db),
) -> list[AdminUserOut]:
    """Liste des comptes utilisateurs (administrateurs uniquement — F10)."""
    result = await db.execute(select(User).order_by(User.created_at.desc()))
    return [_to_admin_user_out(u) for u in result.scalars().all()]


@router.patch(
    "/users/{user_id}/status",
    response_model=AdminUserOut,
    dependencies=[Depends(verify_csrf)],
)
async def update_user_status(
    user_id: uuid.UUID,
    payload: UpdateUserStatusRequest,
    request: Request,
    admin_user: User = AdminOnly,
    db: AsyncSession = Depends(get_db),
) -> AdminUserOut:
    """Active ou désactive un compte et révoque ses sessions si désactivé."""
    result = await db.execute(select(User).where(User.id == user_id))
    target = result.scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable.")

    previous_status = target.status
    target.status = payload.status.value
    if payload.status == UserStatus.DISABLED:
        await _revoke_all_user_refresh_tokens(db, target.id)

    await record_audit(
        db,
        action="admin.user_status_updated",
        target_type="user",
        actor_id=admin_user.id,
        target_id=target.id,
        details={"from": previous_status, "to": target.status},
        request=request,
    )
    await db.commit()
    await db.refresh(target)
    return _to_admin_user_out(target)


@router.put(
    "/users/{user_id}/roles",
    response_model=AdminUserOut,
    dependencies=[Depends(verify_csrf)],
)
async def update_user_roles(
    user_id: uuid.UUID,
    payload: UpdateUserRolesRequest,
    request: Request,
    admin_user: User = AdminOnly,
    db: AsyncSession = Depends(get_db),
) -> AdminUserOut:
    """Met à jour les rôles cumulés d'un utilisateur (F10 + traçabilité audit)."""
    result = await db.execute(select(User).where(User.id == user_id))
    target = result.scalar_one_or_none()
    if target is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Utilisateur introuvable.")

    requested_names = sorted({r.value for r in payload.roles})
    roles_result = await db.execute(select(Role).where(Role.name.in_(requested_names)))
    found_roles = list(roles_result.scalars().all())
    found_names = {r.name for r in found_roles}

    for missing_name in set(requested_names) - found_names:
        role = Role(name=missing_name, description=missing_name)
        db.add(role)
        found_roles.append(role)
    await db.flush()

    previous_roles = target.role_names
    target.roles = found_roles

    await record_audit(
        db,
        action="admin.user_roles_updated",
        target_type="user",
        actor_id=admin_user.id,
        target_id=target.id,
        details={"from": previous_roles, "to": requested_names},
        request=request,
    )
    await db.commit()
    await db.refresh(target)
    return _to_admin_user_out(target)


@router.post(
    "/programs",
    response_model=ProgramOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf)],
)
async def create_program(
    payload: CreateProgramRequest,
    request: Request,
    admin_user: User = AdminOnly,
    db: AsyncSession = Depends(get_db),
) -> ProgramOut:
    code = payload.code.strip().upper()
    existing = await db.execute(select(Program).where(Program.code == code))
    if existing.scalar_one_or_none() is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Cette filière existe déjà.")

    program = Program(code=code, label=payload.label.strip())
    db.add(program)
    await db.flush()

    await record_audit(
        db,
        action="admin.program_created",
        target_type="program",
        actor_id=admin_user.id,
        target_id=program.id,
        details={"code": program.code},
        request=request,
    )
    await db.commit()
    return ProgramOut.model_validate(program)


@router.post(
    "/promotions",
    response_model=PromotionOut,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(verify_csrf)],
)
async def create_promotion(
    payload: CreatePromotionRequest,
    request: Request,
    admin_user: User = AdminOnly,
    db: AsyncSession = Depends(get_db),
) -> PromotionOut:
    prog = await db.execute(select(Program).where(Program.id == payload.program_id))
    if prog.scalar_one_or_none() is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Filière introuvable.")

    promotion = Promotion(
        label=payload.label.strip(),
        academic_year=payload.academic_year.strip(),
        program_id=payload.program_id,
    )
    db.add(promotion)
    await db.flush()

    await record_audit(
        db,
        action="admin.promotion_created",
        target_type="promotion",
        actor_id=admin_user.id,
        target_id=promotion.id,
        details={"label": promotion.label, "academic_year": promotion.academic_year},
        request=request,
    )
    await db.commit()
    return PromotionOut.model_validate(promotion)


@router.get("/feedbacks", response_model=list[FeedbackOut])
async def list_feedbacks(
    _admin: User = AdminOnly,
    db: AsyncSession = Depends(get_db),
) -> list[FeedbackOut]:
    rows = (await db.execute(select(Feedback).order_by(Feedback.created_at.desc()))).scalars().all()
    return [FeedbackOut.model_validate(row) for row in rows]


@router.patch(
    "/feedbacks/{feedback_id}",
    response_model=FeedbackOut,
    dependencies=[Depends(verify_csrf)],
)
async def update_feedback_status(
    feedback_id: uuid.UUID,
    payload: FeedbackStatusUpdateRequest,
    request: Request,
    admin_user: User = AdminOnly,
    db: AsyncSession = Depends(get_db),
) -> FeedbackOut:
    item = (await db.execute(select(Feedback).where(Feedback.id == feedback_id))).scalar_one_or_none()
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Retour introuvable.")
    item.status = payload.status.value
    await record_audit(
        db,
        action="admin.feedback_updated",
        target_type="feedback",
        actor_id=admin_user.id,
        target_id=item.id,
        details={"status": item.status},
        request=request,
    )
    await db.commit()
    await db.refresh(item)
    return FeedbackOut.model_validate(item)
