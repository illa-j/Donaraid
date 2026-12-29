import pytest
from pydantic import ValidationError
from sqlalchemy import make_url

from adapters.settings import settings
from adapters.settings.database import DatabaseSettings
from adapters.settings.stars import StarsSettings
from adapters.settings.tokens import JwtTokenSettings


def _config(**overrides: object) -> DatabaseSettings:
    values: dict[str, object] = {
        "POSTGRES_HOST": "db",
        "POSTGRES_DB_PORT": 5432,
        "POSTGRES_USER": "user",
        "POSTGRES_PASSWORD": "p@ss:/word",
        "POSTGRES_DB": "donaraid",
    }
    values.update(overrides)
    return DatabaseSettings(_env_file=None, **values)


def test_database_urls_use_async_and_sync_drivers() -> None:
    config = _config()

    assert config.DATABASE_URL_ASYNC.startswith("postgresql+asyncpg://")
    assert config.DATABASE_URL_SYNC.startswith("postgresql://")

    async_url = make_url(config.DATABASE_URL_ASYNC)
    sync_url = make_url(config.DATABASE_URL_SYNC)

    assert async_url.drivername == "postgresql+asyncpg"
    assert sync_url.drivername == "postgresql"
    assert async_url.host == "db"
    assert async_url.port == 5432
    assert async_url.username == "user"
    assert async_url.password == "p@ss:/word"
    assert async_url.database == "donaraid"
    assert sync_url.password == "p@ss:/word"


def test_database_settings_defaults() -> None:
    config = _config()

    assert config.DB_POOL_SIZE == 2
    assert config.DB_MAX_OVERFLOW == 2


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("DB_POOL_SIZE", 0),
        ("DB_MAX_OVERFLOW", -1),
    ],
)
def test_database_settings_validate_pool_bounds(field: str, value: int) -> None:
    with pytest.raises(ValidationError):
        _config(**{field: value})


def test_database_settings_read_from_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("POSTGRES_HOST", "env-db")
    monkeypatch.setenv("POSTGRES_DB", "env-db-name")

    config = DatabaseSettings(_env_file=None)

    assert config.POSTGRES_HOST == "env-db"
    assert config.POSTGRES_DB == "env-db-name"


def test_settings_expose_database_settings() -> None:
    assert isinstance(settings.DATABASE_SETTINGS, DatabaseSettings)


def _jwt_config(**overrides: object) -> JwtTokenSettings:
    values: dict[str, object] = {
        "SECRET_KEY_ACCESS": "a" * 32,
        "SECRET_KEY_REFRESH": "b" * 32,
        "ACCESS_KEY_TIMEDELTA_MINUTES": 60,
        "REFRESH_KEY_TIMEDELTA_MINUTES": 1440,
    }
    values.update(overrides)
    return JwtTokenSettings(_env_file=None, **values)


def test_jwt_settings_validate_secrets_and_windows() -> None:
    valid = _jwt_config()
    assert valid.SECRET_KEY_ACCESS == "a" * 32
    assert valid.REFRESH_KEY_TIMEDELTA_MINUTES == 1440

    with pytest.raises(ValidationError):
        _jwt_config(SECRET_KEY_ACCESS="short")
    with pytest.raises(ValidationError):
        _jwt_config(SECRET_KEY_REFRESH="short")
    with pytest.raises(ValidationError):
        _jwt_config(SECRET_KEY_REFRESH="a" * 32)
    with pytest.raises(ValidationError):
        _jwt_config(REFRESH_KEY_TIMEDELTA_MINUTES=60)
    with pytest.raises(ValidationError):
        _jwt_config(
            ACCESS_KEY_TIMEDELTA_MINUTES=2000,
            REFRESH_KEY_TIMEDELTA_MINUTES=1440,
        )


def test_stars_settings_validate_pricing() -> None:
    valid = StarsSettings(_env_file=None)
    assert valid.MIN_CREDITS == 1
    assert valid.MAX_CREDITS == 10_000

    with pytest.raises(ValidationError):
        StarsSettings(_env_file=None, STARS_PER_CREDIT=0)
    with pytest.raises(ValidationError):
        StarsSettings(_env_file=None, MIN_CREDITS=0)
    with pytest.raises(ValidationError):
        StarsSettings(_env_file=None, MAX_CREDITS=0)


def test_settings_expose_auth_and_payment_settings() -> None:
    assert isinstance(settings.JWT_TOKEN_SETTINGS, JwtTokenSettings)
    assert isinstance(settings.STARS_SETTINGS, StarsSettings)
