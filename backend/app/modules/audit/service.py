from __future__ import annotations

import uuid
from typing import Any

from fastapi import Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.security import truncate_ip
from app.modules.audit.models import AuditLog


def extract_client_ip(request: Request | None) -> str | None:
    if request is None:
        return None
    # X-Forwarded-For n'est lu que derrière un proxy de confiance, et seulement l'entrée ajoutée par ce
    # proxy (la plus à droite) : les entrées de gauche sont fournies par le client et falsifiables.
    proxies = get_settings().trusted_proxy_count
    forwarded = request.headers.get("x-forwarded-for")
    if proxies > 0 and forwarded:
        hops = [h.strip() for h in forwarded.split(",") if h.strip()]
        if len(hops) >= proxies:
            return hops[-proxies]
    return request.client.host if request.client else None


async def record_audit(
    db: AsyncSession,
    *,
    action: str,
    target_type: str,
    actor_id: uuid.UUID | None = None,
    target_id: str | uuid.UUID | None = None,
    details: dict[str, Any] | None = None,
    request: Request | None = None,
) -> AuditLog:
    """Enregistre un événement immuable dans le journal d'audit avec IP tronquée."""
    entry = AuditLog(
        actor_id=actor_id,
        action=action,
        target_type=target_type,
        target_id=str(target_id) if target_id is not None else None,
        details=details or {},
        ip_truncated=truncate_ip(extract_client_ip(request)),
    )
    db.add(entry)
    return entry

