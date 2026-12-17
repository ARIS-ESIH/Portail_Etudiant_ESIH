from __future__ import annotations

import pytest
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.modules.auth.dependencies import (
    ACCESS_COOKIE_NAME,
    CSRF_COOKIE_NAME,
    CSRF_HEADER_NAME,
    REFRESH_COOKIE_NAME,
)
from app.modules.users.models import RoleName
from tests.conftest import create_user_with_role, make_totp_code


@pytest.mark.asyncio
async def test_register_rejects_non_institutional_email(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "etudiant@gmail.com",
            "password": "BonMotDePasse#2027",
            "display_name": "Jean Baptiste",
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_register_rejects_common_password(client: AsyncClient) -> None:
    response = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "jean.baptiste@esih.edu",
            "password": "motdepasse123",
            "display_name": "Jean Baptiste",
        },
    )
    assert response.status_code == 400


@pytest.mark.asyncio
async def test_full_auth_lifecycle_and_refresh_rotation(client: AsyncClient) -> None:
    # 1. Inscription
    reg = await client.post(
        "/api/v1/auth/register",
        json={
            "email": "marie.pierre@esih.edu",
            "password": "MonMotDePasseSolide#2027",
            "display_name": "Marie Pierre",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["dev_verification_token"]
    assert token is not None

    # 2. Connexion refusée avant vérification
    pre_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "marie.pierre@esih.edu", "password": "MonMotDePasseSolide#2027"},
    )
    assert pre_login.status_code == 403

    # 3. Vérification email (usage unique)
    verify = await client.post("/api/v1/auth/verify-email", json={"token": token})
    assert verify.status_code == 200
    verify_again = await client.post("/api/v1/auth/verify-email", json={"token": token})
    assert verify_again.status_code == 400

    # 4. Connexion -> cookies HttpOnly + CSRF
    login = await client.post(
        "/api/v1/auth/login",
        json={"email": "marie.pierre@esih.edu", "password": "MonMotDePasseSolide#2027"},
    )
    assert login.status_code == 200
    assert ACCESS_COOKIE_NAME in client.cookies
    assert REFRESH_COOKIE_NAME in client.cookies
    assert CSRF_COOKIE_NAME in client.cookies

    first_refresh = client.cookies[REFRESH_COOKIE_NAME]

    # 5. Accès au profil
    me = await client.get("/api/v1/users/me")
    assert me.status_code == 200
    assert me.json()["display_name"] == "Marie Pierre"

    # 6. Mise à jour du profil exige CSRF
    no_csrf = await client.patch("/api/v1/users/me", json={"display_name": "Marie P."})
    assert no_csrf.status_code == 403

    with_csrf = await client.patch(
        "/api/v1/users/me",
        json={"display_name": "Marie P."},
        headers={CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]},
    )
    assert with_csrf.status_code == 200
    assert with_csrf.json()["display_name"] == "Marie P."

    # 7. Rotation du refresh token
    rotated = await client.post("/api/v1/auth/refresh")
    assert rotated.status_code == 200
    second_refresh = client.cookies[REFRESH_COOKIE_NAME]
    assert second_refresh != first_refresh

    # 8. Réutilisation de l'ancien refresh token -> révocation de toute la famille
    client.cookies.set(REFRESH_COOKIE_NAME, first_refresh)
    reused = await client.post("/api/v1/auth/refresh")
    assert reused.status_code == 401

    client.cookies.set(REFRESH_COOKIE_NAME, second_refresh)
    revoked_family = await client.post("/api/v1/auth/refresh")
    assert revoked_family.status_code == 401


@pytest.mark.asyncio
async def test_forgot_password_anti_enumeration_and_reset_revokes_sessions(
    client: AsyncClient,
    db_session: AsyncSession,
) -> None:
    await create_user_with_role(db_session, email="paul.louis@esih.edu")

    existing = await client.post("/api/v1/auth/forgot-password", json={"email": "paul.louis@esih.edu"})
    unknown = await client.post("/api/v1/auth/forgot-password", json={"email": "inconnu@esih.edu"})
    assert existing.status_code == 200
    assert unknown.status_code == 200
    assert existing.json()["message"] == unknown.json()["message"]

    reset_token = existing.json()["dev_reset_token"]
    assert reset_token is not None

    reset = await client.post(
        "/api/v1/auth/reset-password",
        json={"token": reset_token, "new_password": "NouveauMotDePasse#2027"},
    )
    assert reset.status_code == 200

    old_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "paul.louis@esih.edu", "password": "SuperSecret#2027"},
    )
    assert old_login.status_code == 401

    new_login = await client.post(
        "/api/v1/auth/login",
        json={"email": "paul.louis@esih.edu", "password": "NouveauMotDePasse#2027"},
    )
    assert new_login.status_code == 200


@pytest.mark.asyncio
async def test_admin_requires_2fa_totp(client: AsyncClient, db_session: AsyncSession) -> None:
    # Admin sans 2FA bloqué à la connexion (Section 4.1)
    await create_user_with_role(
        db_session,
        email="admin.no2fa@esih.edu",
        role_name=RoleName.ADMIN,
        enable_totp=False,
    )
    blocked = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin.no2fa@esih.edu", "password": "SuperSecret#2027"},
    )
    assert blocked.status_code == 403

    # Admin avec 2FA : refusé sans code, accepté avec code valide
    _, secret = await create_user_with_role(
        db_session,
        email="admin.2fa@esih.edu",
        role_name=RoleName.ADMIN,
        enable_totp=True,
    )
    assert secret is not None

    missing_code = await client.post(
        "/api/v1/auth/login",
        json={"email": "admin.2fa@esih.edu", "password": "SuperSecret#2027"},
    )
    assert missing_code.status_code == 401

    valid = await client.post(
        "/api/v1/auth/login",
        json={
            "email": "admin.2fa@esih.edu",
            "password": "SuperSecret#2027",
            "totp_code": make_totp_code(secret),
        },
    )
    assert valid.status_code == 200

