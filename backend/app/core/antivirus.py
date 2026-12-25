"""Analyse antivirus des téléversements via le démon ClamAV (clamd), protocole INSTREAM (annexe C, point 7).

Sans CLAMAV_HOST, l'analyse est désactivée : c'est permis en local uniquement, la configuration refuse de
démarrer en staging/production sans antivirus (voir app/core/config.py).
"""

from __future__ import annotations

import asyncio
import logging
import struct
from dataclasses import dataclass

from app.core.config import get_settings

logger = logging.getLogger(__name__)

CHUNK_SIZE = 64 * 1024
TIMEOUT_SECONDS = 30


class AntivirusUnavailable(Exception):
    """Le démon clamd est injoignable ou a répondu de façon inattendue."""


@dataclass(frozen=True)
class ScanResult:
    clean: bool
    signature: str | None = None
    skipped: bool = False


async def _instream(host: str, port: int, content: bytes) -> str:
    reader, writer = await asyncio.wait_for(asyncio.open_connection(host, port), TIMEOUT_SECONDS)
    try:
        writer.write(b"zINSTREAM\0")
        for start in range(0, len(content), CHUNK_SIZE):
            chunk = content[start : start + CHUNK_SIZE]
            writer.write(struct.pack("!L", len(chunk)) + chunk)
        writer.write(struct.pack("!L", 0))
        await writer.drain()
        reply = await asyncio.wait_for(reader.read(4096), TIMEOUT_SECONDS)
    finally:
        writer.close()
        await writer.wait_closed()
    return reply.rstrip(b"\0\n").decode("utf-8", "replace")


def parse_clamd_reply(reply: str) -> ScanResult:
    """« stream: OK » → sain ; « stream: Eicar-Signature FOUND » → infecté ; le reste → erreur."""
    body = reply.split(":", 1)[-1].strip()
    if body == "OK":
        return ScanResult(clean=True)
    if body.endswith("FOUND"):
        return ScanResult(clean=False, signature=body.removesuffix("FOUND").strip())
    raise AntivirusUnavailable(f"Réponse clamd inattendue : {reply!r}")


async def scan_bytes(content: bytes) -> ScanResult:
    settings = get_settings()
    if not settings.clamav_host:
        logger.warning("Antivirus désactivé (CLAMAV_HOST vide) : fichier accepté sans analyse.")
        return ScanResult(clean=True, skipped=True)
    try:
        reply = await _instream(settings.clamav_host, settings.clamav_port, content)
    except (OSError, TimeoutError) as exc:
        raise AntivirusUnavailable(str(exc)) from exc
    return parse_clamd_reply(reply)
