from functools import lru_cache

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

DEFAULT_SECRET_KEY = "changeme_local_only_not_for_production"
DEPLOYED_ENVIRONMENTS = frozenset({"staging", "production"})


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

    secret_key: str = DEFAULT_SECRET_KEY
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    allowed_email_domains: str = "esih.edu"
    cookie_secure: bool = False
    cookie_samesite: str = "lax"
    cors_origins: str = "http://localhost:3000"
    # Nombre de proxys de confiance devant l'API (Caddy = 1). 0 : l'en-tête X-Forwarded-For est ignoré.
    trusted_proxy_count: int = 0

    storage_backend: str = "local"
    storage_local_path: str = "/var/lib/aris-portal/uploads"
    max_upload_size_mb: int = 10
    # Antivirus ClamAV (démon clamd). Vide : analyse désactivée (autorisé en local uniquement).
    clamav_host: str = ""
    clamav_port: int = 3310

    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_email: str = "no-reply@esih.edu"
    smtp_from_name: str = "Portail Étudiant ESIH"
    smtp_use_tls: bool = True
    frontend_base_url: str = "http://localhost:3000"

    @property
    def is_deployed(self) -> bool:
        return self.environment.lower() in DEPLOYED_ENVIRONMENTS

    @model_validator(mode="after")
    def _refuse_unsafe_deployment(self) -> "Settings":
        """Refuse de démarrer en staging/production avec une configuration dangereuse (annexe C)."""
        if not self.is_deployed:
            return self
        problems: list[str] = []
        if self.secret_key == DEFAULT_SECRET_KEY or len(self.secret_key) < 32:
            problems.append("SECRET_KEY doit être une valeur aléatoire d'au moins 32 caractères")
        if not self.cookie_secure:
            problems.append("COOKIE_SECURE doit valoir true (cookies réservés à HTTPS)")
        if not self.frontend_base_url.startswith("https://"):
            problems.append("FRONTEND_BASE_URL doit commencer par https://")
        if not self.smtp_host or self.smtp_host == "localhost":
            problems.append("SMTP_HOST doit désigner un vrai serveur d'envoi (liens de vérification)")
        if not self.clamav_host:
            problems.append("CLAMAV_HOST doit être renseigné (analyse antivirus des téléversements)")
        if "changeme" in self.database_url:
            problems.append("DATABASE_URL utilise encore le mot de passe par défaut")
        if problems:
            raise ValueError("Configuration refusée pour " + self.environment + " : " + " ; ".join(problems))
        return self

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def allowed_domain_list(self) -> list[str]:
        return [d.strip().lower() for d in self.allowed_email_domains.split(",") if d.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

