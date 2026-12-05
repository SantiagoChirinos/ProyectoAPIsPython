from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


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
    jwt_secret_key: str = "dev-only-change-me-in-env"
    jwt_algorithm: str = "HS256"
    jwt_access_token_expire_minutes: int = 60
    initial_admin_email: str = "admin@example.com"
    initial_admin_password: str = "changeme_admin_password"


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()
