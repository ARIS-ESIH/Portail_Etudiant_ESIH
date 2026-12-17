from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db
from app.modules.audit.models import AuditLog
from app.modules.audit.schemas import AuditLogListResponse, AuditLogOut
from app.modules.auth.dependencies import require_roles
from app.modules.users.models import RoleName, User

router = APIRouter(prefix="/audit", tags=["Journal d'audit"])


@router.get("/logs", response_model=AuditLogListResponse)
async def list_audit_logs(
    action: str | None = Query(default=None, max_length=80),
    target_type: str | None = Query(default=None, max_length=64),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    _admin: User = Depends(require_roles(RoleName.ADMIN)),
    db: AsyncSession = Depends(get_db),
) -> AuditLogListResponse:
    """Consultation du journal d'audit (administrateurs uniquement — Section 4.2)."""
    filters = []
    if action:
        filters.append(AuditLog.action == action)
    if target_type:
        filters.append(AuditLog.target_type == target_type)

    total_stmt = select(func.count()).select_from(AuditLog)
    items_stmt = select(AuditLog).order_by(AuditLog.created_at.desc()).limit(limit).offset(offset)
    if filters:
        total_stmt = total_stmt.where(*filters)
        items_stmt = items_stmt.where(*filters)

    total = int((await db.execute(total_stmt)).scalar_one())
    rows = (await db.execute(items_stmt)).scalars().all()

    return AuditLogListResponse(
        items=[AuditLogOut.model_validate(row) for row in rows],
        total=total,
        limit=limit,
        offset=offset,
    )
