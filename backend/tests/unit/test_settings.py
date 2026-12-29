import pytest
from pydantic import ValidationError
from sqlalchemy import make_url

from adapters.settings import settings
from adapters.settings.database import DatabaseSettings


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
