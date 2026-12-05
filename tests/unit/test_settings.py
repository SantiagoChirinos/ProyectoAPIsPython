from app.infrastructure.config.settings import Settings, get_settings


def test_settings_reads_environment_variables(monkeypatch) -> None:
    monkeypatch.setenv("APP_NAME", "Test Orders API")
    monkeypatch.setenv("APP_ENV", "testing")
    monkeypatch.setenv("DATABASE_URL", "postgresql+psycopg://u:p@localhost:5432/testdb")
    monkeypatch.setenv("JWT_SECRET_KEY", "test-secret")
    monkeypatch.setenv("JWT_ALGORITHM", "HS256")
    monkeypatch.setenv("JWT_ACCESS_TOKEN_EXPIRE_MINUTES", "30")
    monkeypatch.setenv("INITIAL_ADMIN_EMAIL", "root@example.com")
    monkeypatch.setenv("INITIAL_ADMIN_PASSWORD", "root-pass")

    settings = Settings(_env_file=None)

    assert settings.app_name == "Test Orders API"
    assert settings.app_env == "testing"
    assert settings.database_url == "postgresql+psycopg://u:p@localhost:5432/testdb"
    assert settings.jwt_secret_key == "test-secret"
    assert settings.jwt_algorithm == "HS256"
    assert settings.jwt_access_token_expire_minutes == 30
    assert settings.initial_admin_email == "root@example.com"
    assert settings.initial_admin_password == "root-pass"


def test_get_settings_returns_cached_instance() -> None:
    get_settings.cache_clear()
    try:
        first = get_settings()
        second = get_settings()
        assert first is second
    finally:
        get_settings.cache_clear()
