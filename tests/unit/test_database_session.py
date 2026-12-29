from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from sqlalchemy import String, Uuid, delete, func, select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
)
from sqlalchemy.orm import Mapped, mapped_column

import adapters.database.database_session as database_session
from adapters.database.models import Base


class RowModel(Base):
    __tablename__ = "test_session_rows"

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    name: Mapped[str] = mapped_column(String(50), nullable=False)


@pytest_asyncio.fixture(autouse=True, loop_scope="session")
async def _use_test_session_factory(
    db_engine: AsyncEngine,
    session_factory: async_sessionmaker[AsyncSession],
    monkeypatch: pytest.MonkeyPatch,
) -> AsyncIterator[None]:
    async def clear_rows() -> None:
        async with db_engine.begin() as connection:
            await connection.execute(delete(RowModel))

    await clear_rows()
    monkeypatch.setattr(database_session, "_async_session", session_factory)
    yield
    await clear_rows()


async def _count(factory: async_sessionmaker[AsyncSession]) -> int:
    async with factory() as session:
        result = await session.scalar(select(func.count()).select_from(RowModel))
        return int(result or 0)


async def test_session_scope_commits_and_rolls_back(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with database_session.session_scope() as session:
        session.add(RowModel(name="kept"))
    assert await _count(session_factory) == 1

    with pytest.raises(RuntimeError):
        async with database_session.session_scope() as session:
            session.add(RowModel(name="dropped"))
            raise RuntimeError("boom")
    assert await _count(session_factory) == 1


async def test_get_async_db_commits_and_rolls_back(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async for session in database_session.get_async_db():
        session.add(RowModel(name="kept"))
    assert await _count(session_factory) == 1

    dependency = asynccontextmanager(database_session.get_async_db)
    with pytest.raises(RuntimeError):
        async with dependency() as session:
            session.add(RowModel(name="dropped"))
            raise RuntimeError("boom")
    assert await _count(session_factory) == 1
