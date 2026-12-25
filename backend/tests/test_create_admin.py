"""Le premier administrateur peut être créé et se connecter avec sa 2FA (critère d'acceptation 4)."""

from __future__ import annotations

import pyotp
import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.cli import create_admin as cli
from app.modules.audit.models import AuditLog


@pytest.mark.asyncio
async def test_bootstrap_admin_can_log_in_with_totp(
    client: AsyncClient, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch
) -> None:
    factory = async_sessionmaker(bind=db_session.bind, expire_on_commit=False)
    monkeypatch.setattr(cli, "AsyncSessionLocal", factory)

    user, secret, created = await cli.create_admin("Direction.Portail@esih.edu", "Direction", "Portail#Admin-2027")
    assert created and user.totp_enabled

    no_code = await client.post(
        "/api/v1/auth/login", json={"email": "direction.portail@esih.edu", "password": "Portail#Admin-2027"}
    )
    assert no_code.status_code == 401

    login = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "direction.portail@esih.edu",
            "password": "Portail#Admin-2027",
            "totp_code": pyotp.TOTP(secret).now(),
        },
    )
    assert login.status_code == 200
    assert (await client.get("/api/v1/audit/logs")).status_code == 200

    async with factory() as db:
        from sqlalchemy import select

        actions = (await db.execute(select(AuditLog.action))).scalars().all()
    assert "admin.bootstrap_created" in actions


@pytest.mark.asyncio
async def test_bootstrap_refuses_foreign_domain(db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(cli, "AsyncSessionLocal", async_sessionmaker(bind=db_session.bind, expire_on_commit=False))
    with pytest.raises(SystemExit, match="domaine"):
        await cli.create_admin("pirate@gmail.com", "X", "Portail#Admin-2027")
