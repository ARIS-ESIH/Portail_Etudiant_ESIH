from __future__ import annotations

import secrets
import uuid
from collections.abc import Callable

import jwt
from fastapi import Depends, HTTPException, Request, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.security import decode_access_token
from app.db.session import get_db
from app.modules.users.models import RoleName, User, UserStatus

ACCESS_COOKIE_NAME = "aris_access_token"
REFRESH_COOKIE_NAME = "aris_refresh_token"
CSRF_COOKIE_NAME = "aris_csrf_token"
CSRF_HEADER_NAME = "X-CSRF-Token"


async def get_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User:
    token = request.cookies.get(ACCESS_COOKIE_NAME)
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentification requise.",
        )

    try:
        payload = decode_access_token(token)
        user_id = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError) as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session invalide ou expirée.",
        ) from exc

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or user.status != UserStatus.ACTIVE.value:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Compte inactif ou introuvable.",
        )
    return user


async def get_optional_current_user(
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> User | None:
    """Retourne l'utilisateur authentifié s'il dispose d'une session valide, sinon None."""
    token = request.cookies.get(ACCESS_COOKIE_NAME)
    if not token:
        return None
    try:
        payload = decode_access_token(token)
        user_id = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        return None

    result = await db.execute(select(User).where(User.id == user_id))
    user = result.scalar_one_or_none()
    if user is None or user.status != UserStatus.ACTIVE.value:
        return None
    return user


def verify_csrf(request: Request) -> None:
    """Protection CSRF (double-submit cookie) sur les requêtes mutantes authentifiées."""
    if request.method in {"GET", "HEAD", "OPTIONS"}:
        return
    cookie_token = request.cookies.get(CSRF_COOKIE_NAME)
    header_token = request.headers.get(CSRF_HEADER_NAME)
    if not cookie_token or not header_token or not secrets.compare_digest(cookie_token, header_token):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Jeton anti-CSRF manquant ou invalide.",
        )


def require_roles(*allowed_roles: RoleName | str) -> Callable[..., User]:
    """Dépendance RBAC vérifiée côté serveur à chaque requête (Section 4.2)."""
    allowed = {r.value if isinstance(r, RoleName) else r for r in allowed_roles}

    async def _checker(current_user: User = Depends(get_current_user)) -> User:
        if not any(role in allowed for role in current_user.role_names):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Droits insuffisants pour cette action.",
            )
        return current_user

    return _checker

