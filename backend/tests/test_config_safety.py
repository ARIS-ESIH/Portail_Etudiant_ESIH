"""La configuration refuse de démarrer en production avec des réglages dangereux (annexe C, points 1, 3, 7, 9)."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from app.core.config import Settings

SAFE_PRODUCTION = {
    "environment": "production",
    "secret_key": "x" * 48,
    "cookie_secure": True,
    "frontend_base_url": "https://portail.esih.edu",
    "smtp_host": "smtp.esih.edu",
    "clamav_host": "clamav",
    "database_url": "postgresql+asyncpg://aris:motdepasse-fort@db:5432/aris",
}


def test_safe_production_settings_are_accepted() -> None:
    assert Settings(_env_file=None, **SAFE_PRODUCTION).is_deployed


@pytest.mark.parametrize(
    ("field", "value", "message"),
    [
        ("secret_key", "changeme_local_only_not_for_production", "SECRET_KEY"),
        ("secret_key", "trop-courte", "SECRET_KEY"),
        ("cookie_secure", False, "COOKIE_SECURE"),
        ("frontend_base_url", "http://portail.esih.edu", "FRONTEND_BASE_URL"),
        ("smtp_host", "", "SMTP_HOST"),
        ("clamav_host", "", "CLAMAV_HOST"),
        ("database_url", "postgresql+asyncpg://aris:changeme_local_only@db/aris", "DATABASE_URL"),
    ],
)
def test_unsafe_production_settings_are_refused(field: str, value: object, message: str) -> None:
    with pytest.raises(ValidationError, match=message):
        Settings(_env_file=None, **{**SAFE_PRODUCTION, field: value})


def test_local_environment_keeps_developer_defaults() -> None:
    assert not Settings(_env_file=None, environment="local").is_deployed
