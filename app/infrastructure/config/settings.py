from functools import lru_cache
from typing import Self

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# HS256 requiere una clave de al menos 32 bytes (RFC 7518, sección 3.2).
MIN_JWT_SECRET_BYTES = 32
# Valor de plantilla de `.env.example`; nunca debe usarse en producción.
EXAMPLE_JWT_SECRET_KEY = "replace_with_a_secure_random_secret_key"
_DEVELOPMENT_JWT_SECRET_KEY = "dev-only-insecure-secret-change-me-in-env"


class Settings(BaseSettings):
    """Application settings loaded from environment variables or .env file."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "API de Gestión de Pedidos y Stock"
    app_env: str = "development"
    database_url: str = (
        "postgresql+psycopg://postgres:changeme_local_only@localhost:5432/orders_stock_db"
    )
    jwt_secret_key: str = _DEVELOPMENT_JWT_SECRET_KEY
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60
    initial_admin_email: str = "admin@example.com"
    initial_admin_password: str = "changeme_admin_password"

    @model_validator(mode="after")
    def _require_strong_jwt_secret_in_production(self) -> Self:
        if self.app_env.lower() != "production":
            return self
        if self.jwt_secret_key in {EXAMPLE_JWT_SECRET_KEY, _DEVELOPMENT_JWT_SECRET_KEY}:
            raise ValueError("JWT_SECRET_KEY must be changed from its example value in production.")
        if len(self.jwt_secret_key.encode()) < MIN_JWT_SECRET_BYTES:
            raise ValueError(
                f"JWT_SECRET_KEY must be at least {MIN_JWT_SECRET_BYTES} bytes in production."
            )
        return self


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
