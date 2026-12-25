"""Téléversements : contenu conforme à l'extension et analyse antivirus ClamAV (annexe C, point 7)."""

from __future__ import annotations

import asyncio
import struct
from collections.abc import AsyncGenerator
from pathlib import Path

import pytest
import pytest_asyncio
from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.antivirus import AntivirusUnavailable, parse_clamd_reply
from app.core.config import get_settings
from app.modules.auth.dependencies import CSRF_COOKIE_NAME, CSRF_HEADER_NAME
from app.modules.users.models import RoleName
from tests.conftest import create_user_with_role

# Fichier de test antivirus standard (inoffensif, reconnu par tous les antivirus)
EICAR = b"X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*"


async def _fake_clamd(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    """Imite clamd : lit la commande INSTREAM et les blocs, répond FOUND si la signature EICAR est présente."""
    await reader.readexactly(len(b"zINSTREAM\0"))
    data = b""
    while True:
        (size,) = struct.unpack("!L", await reader.readexactly(4))
        if size == 0:
            break
        data += await reader.readexactly(size)
    reply = b"stream: Eicar-Signature FOUND\0" if b"EICAR-STANDARD" in data else b"stream: OK\0"
    writer.write(reply)
    await writer.drain()
    writer.close()


@pytest_asyncio.fixture
async def clamd(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> AsyncGenerator[None, None]:
    server = await asyncio.start_server(_fake_clamd, "127.0.0.1", 0)
    port = server.sockets[0].getsockname()[1]
    settings = get_settings()
    monkeypatch.setattr(settings, "clamav_host", "127.0.0.1")
    monkeypatch.setattr(settings, "clamav_port", port)
    monkeypatch.setattr(settings, "storage_local_path", str(tmp_path))
    yield
    server.close()
    await server.wait_closed()


async def _login_teacher(client: AsyncClient, db_session: AsyncSession) -> dict[str, str]:
    await create_user_with_role(db_session, email="prof.av@esih.edu", role_name=RoleName.TEACHER)
    await client.post("/api/v1/auth/login", json={"email": "prof.av@esih.edu", "password": "SuperSecret#2027"})
    return {CSRF_HEADER_NAME: client.cookies[CSRF_COOKIE_NAME]}


async def _upload(client: AsyncClient, csrf: dict[str, str], name: str, content: bytes):
    return await client.post(
        "/api/v1/resources/upload",
        data={"title": "Support de cours", "course_name": "Réseaux", "resource_type": "slides"},
        files={"file": (name, content, "application/octet-stream")},
        headers=csrf,
    )


@pytest.mark.asyncio
async def test_clean_file_is_scanned_and_accepted(client: AsyncClient, db_session: AsyncSession, clamd) -> None:
    csrf = await _login_teacher(client, db_session)
    response = await _upload(client, csrf, "cours.pdf", b"%PDF-1.7 contenu sain")
    assert response.status_code == 201


@pytest.mark.asyncio
async def test_infected_file_is_rejected_and_audited(client: AsyncClient, db_session: AsyncSession, clamd) -> None:
    csrf = await _login_teacher(client, db_session)
    response = await _upload(client, csrf, "notes.txt", EICAR)
    assert response.status_code == 400
    assert "antivirus" in response.json()["detail"]


@pytest.mark.asyncio
async def test_renamed_executable_is_rejected(client: AsyncClient, db_session: AsyncSession, clamd) -> None:
    csrf = await _login_teacher(client, db_session)
    response = await _upload(client, csrf, "sujet.pdf", b"MZ\x90\x00 executable windows")
    assert response.status_code == 400
    assert "ne correspond pas" in response.json()["detail"]


@pytest.mark.asyncio
async def test_upload_refused_when_antivirus_is_down(
    client: AsyncClient, db_session: AsyncSession, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "clamav_host", "127.0.0.1")
    monkeypatch.setattr(settings, "clamav_port", 1)  # aucun démon n'écoute ici
    monkeypatch.setattr(settings, "storage_local_path", str(tmp_path))
    csrf = await _login_teacher(client, db_session)
    response = await _upload(client, csrf, "cours.pdf", b"%PDF-1.7 contenu sain")
    assert response.status_code == 503
    assert list(tmp_path.iterdir()) == []  # rien n'a été stocké


def test_parse_clamd_reply() -> None:
    assert parse_clamd_reply("stream: OK").clean
    infected = parse_clamd_reply("stream: Win.Test.EICAR_HDB-1 FOUND")
    assert not infected.clean and infected.signature == "Win.Test.EICAR_HDB-1"
    with pytest.raises(AntivirusUnavailable):
        parse_clamd_reply("INSTREAM size limit exceeded. ERROR")
