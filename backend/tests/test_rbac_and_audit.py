from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.dependencies import CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from app.modules.users.models import RoleName
from tests.conftest import create_user_with_role, make_totp_code


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "role_name",
    [RoleName.STUDENT, RoleName.DELEGATE, RoleName.CLUB_MANAGER, RoleName.TEACHER],
)
async def test_non_admin_roles_cannot_access_admin_or_audit_routes(
    client: AsyncClient,
    db_session: AsyncSession,
    role_name: RoleName,
) -> None:
    email = f"{role_name.value}@esih.edu"
    await create_user_with_role(db_session, email=email, role_name=role_name)

    login = await client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "SuperSecret#2027"},
    )
    assert login.status_code == 200

    assert (await client.get("/api/v1/admin/users")).status_code == 403
    assert (await client.get("/api/v1/audit/logs")).status_code == 403


@pytest.mark.asyncio
async def test_admin_actions_are_recorded_in_audit_log(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    target_user, _ = await create_user_with_role(
        db_session, email="etudiant.cible@esih.edu", role_name=RoleName.STUDENT
    )
    _, secret = await create_user_with_role(
        db_session,
        email="chef.admin@esih.edu",
        role_name=RoleName.ADMIN,
        enable_totp=True,
    )
    assert secret is not None

    login = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "chef.admin@esih.edu",
            "password": "SuperSecret#2027",
            "totp_code": make_totp_code(secret),
        },
        headers={"X-Forwarded-For": "198.51.100.42"},
    )
    assert login.status_code == 200
    csrf_headers = {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}

    # Promotion de l'étudiant en délégué (cumul de rôles)
    role_update = await client.put(
        f"/api/v1/admin/users/{target_user.id}/roles",
        json={"roles": ["student", "delegate"]},
        headers={**csrf_headers, "X-Forwarded-For": "198.51.100.42"},
    )
    assert role_update.status_code == 200
    assert role_update.json()["roles"] == ["delegate", "student"]

    # Vérification du journal d'audit (IP tronquée en /24)
    audit = await client.get("/api/v1/audit/logs?action=admin.user_roles_updated")
    assert audit.status_code == 200
    payload = audit.json()
    assert payload["total"] == 1
    entry = payload["items"][0]
    assert entry["target_id"] == str(target_user.id)
    assert entry["ip_truncated"] == "198.51.100.0"

