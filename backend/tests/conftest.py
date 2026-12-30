"""Shared test configuration and PostgreSQL fixtures.

The settings singleton is created at import time, so the test environment must
be ready before any adapter module is imported. Values are forced (not
defaulted) so the suite behaves identically with or without a developer's .env.
"""

import os
import subprocess
import sys
from collections.abc import AsyncIterator, Generator
from pathlib import Path

import pytest
import pytest_asyncio
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

TEST_ENV = {
    "POSTGRES_HOST": "127.0.0.1",
    "POSTGRES_DB_PORT": "5432",
    "POSTGRES_USER": "test",
    "POSTGRES_PASSWORD": "test",
    "POSTGRES_DB": "test",
    "DB_POOL_SIZE": "2",
    "DB_MAX_OVERFLOW": "2",
    "JWT_ALGORITHM": "HS256",
    "SECRET_KEY_ACCESS": "test-access-secret-that-is-long-enough-32",
    "SECRET_KEY_REFRESH": "test-refresh-secret-that-is-long-enough-32",
    "ACCESS_KEY_TIMEDELTA_MINUTES": "60",
    "REFRESH_KEY_TIMEDELTA_MINUTES": "10080",
    "COOKIE_SECURE": "false",
    "COOKIE_SAMESITE": "lax",
    "FRONTEND_ORIGINS": "http://localhost:3000",
    "TELEGRAM_BOT_TOKEN": "123456:test-telegram-bot-token",
    "GOOGLE_CLIENT_ID": "test-google-client-id",
    "SECURITY_ENABLED": "false",
    "SECURITY_REDIS_ENABLED": "false",
}

for _key, _value in TEST_ENV.items():
    os.environ[_key] = _value

# docker-py reads DOCKER_HOST, while the Docker CLI may use a context that
# points at a missing Docker Desktop socket. Fall back to the standard local
# socket when the daemon is reachable there.
if "DOCKER_HOST" not in os.environ and Path("/var/run/docker.sock").exists():
    os.environ["DOCKER_HOST"] = "unix:///var/run/docker.sock"

from testcontainers.community.postgres import PostgresContainer  # noqa: E402

from adapters.database import DatabaseManager  # noqa: E402
from adapters.database.models import Base  # noqa: E402

POSTGRES_IMAGE = "postgres:16-alpine"
BACKEND_DIR = Path(__file__).resolve().parents[1]
ALEMBIC_INI = BACKEND_DIR / "src" / "adapters" / "database" / "alembic.ini"


def _to_asyncpg_url(url: str) -> str:
    if url.startswith("postgres://"):
        return "postgresql+asyncpg://" + url.removeprefix("postgres://")
    if url.startswith("postgresql://"):
        return "postgresql+asyncpg://" + url.removeprefix("postgresql://")
    return url


def _run_alembic(postgres_url: str, *args: str) -> None:
    parsed = make_url(postgres_url)
    env = os.environ.copy()
    env.update(
        {
            "POSTGRES_HOST": parsed.host or "127.0.0.1",
            "POSTGRES_DB_PORT": str(parsed.port or 5432),
            "POSTGRES_USER": parsed.username or "test",
            "POSTGRES_PASSWORD": parsed.password or "test",
            "POSTGRES_DB": parsed.database or "test",
        }
    )
    subprocess.run(
        [sys.executable, "-m", "alembic", "-c", str(ALEMBIC_INI), *args],
        cwd=BACKEND_DIR,
        env=env,
        check=True,
    )


@pytest.fixture(scope="session")
def postgres_url() -> Generator[str]:
    """Async PostgreSQL URL for tests.

    Uses TEST_DATABASE_URL when set; otherwise starts a throwaway PostgreSQL
    container via Testcontainers.
    """
    external_url = os.getenv("TEST_DATABASE_URL")
    if external_url:
        yield _to_asyncpg_url(external_url)
        return

    container = PostgresContainer(POSTGRES_IMAGE, driver="asyncpg")
    container.start()
    try:
        yield container.get_connection_url()
    finally:
        container.stop()


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def db_engine(postgres_url: str) -> AsyncIterator[AsyncEngine]:
    """Session-scoped engine; the schema is built by Alembic migrations.

    ``alembic check`` runs once in a separate process (without test-only
    models registered on ``Base.metadata``), so model/migration drift fails the
    suite instead of silently passing against ``create_all``.
    """
    _run_alembic(postgres_url, "upgrade", "head")
    _run_alembic(postgres_url, "check")

    engine = create_async_engine(postgres_url, pool_pre_ping=True)
    # Only test-only tables (declared in test modules) are missing after
    # migrations; checkfirst skips every application table created by Alembic.
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()


@pytest_asyncio.fixture(scope="session", loop_scope="session")
async def session_factory(
    db_engine: AsyncEngine,
) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(db_engine, expire_on_commit=False)


@pytest_asyncio.fixture(loop_scope="session")
async def db_session(db_engine: AsyncEngine) -> AsyncIterator[AsyncSession]:
    """Per-test session inside an outer transaction that is rolled back.

    ``create_savepoint`` makes ``session.commit()`` release a savepoint instead
    of committing the outer transaction, so every test starts with a clean DB.
    """
    async with db_engine.connect() as connection:
        transaction = await connection.begin()
        session = AsyncSession(
            bind=connection,
            join_transaction_mode="create_savepoint",
            expire_on_commit=False,
        )
        try:
            yield session
        finally:
            await session.close()
            await transaction.rollback()


@pytest.fixture
def db(db_session: AsyncSession) -> DatabaseManager:
    return DatabaseManager(db_session)
