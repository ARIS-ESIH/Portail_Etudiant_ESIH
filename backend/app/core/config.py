from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file="../.env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = "local"
    app_name: str = "Portail Étudiant ESIH"
    api_v1_prefix: str = "/api/v1"

    database_url: str = (
        "postgresql+asyncpg://aris_portal:changeme_local_only@localhost:5432/aris_portal"
    )
    redis_url: str | None = None

    secret_key: str = "changeme_local_only_not_for_production"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    allowed_email_domains: str = "esih.edu"
    cookie_secure: bool = False
    cookie_samesite: str = "lax"
    cors_origins: str = "http://localhost:3000"

    storage_backend: str = "local"
    storage_local_path: str = "/var/lib/aris-portal/uploads"
    max_upload_size_mb: int = 10

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "no-reply@esih.edu"
    smtp_from_name: str = "Portail Étudiant ESIH"
    smtp_use_tls: bool = True
    frontend_base_url: str = "http://localhost:3000"

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_domain_list(self) -> list[str]:
        return [d.strip().lower() for d in self.allowed_email_domains.split(",") if d.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

