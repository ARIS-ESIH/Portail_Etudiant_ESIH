from __future__ import annotations

import hashlib
import ipaddress
import secrets
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pyotp
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import get_settings

# Argon2id par défaut (Section 4.1)
_password_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=2,
    hash_len=32,
    salt_len=16,
)

# Extrait de mots de passe courants interdits (extensible par fichier dédié)
COMMON_PASSWORDS: frozenset[str] = frozenset(
    {
        "1234567890",
        "0123456789",
        "password123",
        "motdepasse",
        "motdepasse123",
        "azerty1234",
        "qwerty1234",
        "esih123456",
        "esih20262027",
        "portailesih",
        "administrator",
        "changeme123",
        "letmein123",
        "welcome123",
        "iloveyou123",
    }
)

MIN_PASSWORD_LENGTH = 10


def validate_password_strength(password: str, email: str | None = None) -> None:
    """Vérifie la politique de mot de passe de la section 4.1."""
    if len(password) < MIN_PASSWORD_LENGTH:
        raise ValueError(
            f"Le mot de passe doit contenir au moins {MIN_PASSWORD_LENGTH} caractères."
        )
    normalized = password.strip().lower()
    if normalized in COMMON_PASSWORDS:
        raise ValueError("Ce mot de passe est trop courant. Choisissez-en un plus sûr.")
    if email:
        local_part = email.split("@", 1)[0].lower()
        if len(local_part) >= 4 and local_part in normalized:
            raise ValueError("Le mot de passe ne doit pas contenir votre adresse courriel.")


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False


def password_needs_rehash(password_hash: str) -> bool:
    return _password_hasher.check_needs_rehash(password_hash)


def hash_opaque_token(raw_token: str) -> str:
    """Stocke uniquement l'empreinte SHA-256 des jetons opaques en base."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_opaque_token(nbytes: int = 32) -> tuple[str, str]:
    """Retourne (jeton_brut_pour_client, empreinte_sha256_pour_base)."""
    raw = secrets.token_urlsafe(nbytes)
    return raw, hash_opaque_token(raw)


def create_access_token(user_id: str, roles: list[str]) -> str:
    settings = get_settings()
    now = datetime.now(UTC)
    payload: dict[str, Any] = {
        "sub": user_id,
        "roles": roles,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.access_token_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Type de jeton invalide.")
    return payload


def generate_totp_secret() -> str:
    return pyotp.random_base32()


def build_totp_uri(secret: str, email: str) -> str:
    settings = get_settings()
    return pyotp.TOTP(secret).provisioning_uri(name=email, issuer_name=settings.app_name)


def verify_totp_code(secret: str, code: str) -> bool:
    cleaned = code.strip().replace(" ", "")
    if not cleaned.isdigit() or len(cleaned) != 6:
        return False
    return pyotp.TOTP(secret).verify(cleaned, valid_window=1)


def truncate_ip(ip_address: str | None) -> str | None:
    """Tronque l'adresse IP pour minimisation dans le journal d'audit (Section 3.3)."""
    if not ip_address:
        return None
    try:
        addr = ipaddress.ip_address(ip_address)
    except ValueError:
        return None
    if isinstance(addr, ipaddress.IPv4Address):
        network = ipaddress.IPv4Network(f"{addr}/24", strict=False)
        return str(network.network_address)
    network6 = ipaddress.IPv6Network(f"{addr}/48", strict=False)
    return str(network6.network_address)

