from collections.abc import AsyncIterator
from typing import cast
from uuid import UUID, uuid4

import pytest
import pytest_asyncio
from sqlalchemy import String, Table, Uuid, create_engine, delete, func, select
from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
)
from sqlalchemy.orm import Mapped, mapped_column, sessionmaker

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


async def _raise_in_async_scope(name: str) -> None:
    async with database_session.session_scope() as session:
        session.add(RowModel(name=name))
        raise RuntimeError("boom")


async def _raise_in_get_async_db(name: str) -> None:
    async for session in database_session.get_async_db():
        session.add(RowModel(name=name))
        raise RuntimeError("boom")


def _raise_in_sync_scope(factory: sessionmaker) -> None:
    with database_session.get_sync_db_session() as session:
        session.add(RowModel(name="sync-dropped"))
        raise RuntimeError("boom")


async def test_session_scope_commits_and_rolls_back(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async with database_session.session_scope() as session:
        session.add(RowModel(name="kept"))
    assert await _count(session_factory) == 1

    with pytest.raises(RuntimeError, match="boom"):
        await _raise_in_async_scope("dropped")
    assert await _count(session_factory) == 1


async def test_get_async_db_commits_and_rolls_back(
    session_factory: async_sessionmaker[AsyncSession],
) -> None:
    async for session in database_session.get_async_db():
        session.add(RowModel(name="kept"))
    assert await _count(session_factory) == 1

    with pytest.raises(RuntimeError, match="boom"):
        await _raise_in_get_async_db("dropped")
    assert await _count(session_factory) == 1


def test_sync_session_commits_and_rolls_back(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    engine = create_engine("sqlite:///:memory:")
    cast(Table, RowModel.__table__).create(engine)
    factory = sessionmaker(engine, expire_on_commit=False)
    monkeypatch.setattr(database_session, "_session", factory)

    try:
        with database_session.get_sync_db_session() as session:
            session.add(RowModel(name="sync-kept"))
        with factory() as session:
            assert session.scalar(select(func.count()).select_from(RowModel)) == 1

        with pytest.raises(RuntimeError, match="boom"):
            _raise_in_sync_scope(factory)
        with factory() as session:
            assert session.scalar(select(func.count()).select_from(RowModel)) == 1
    finally:
        engine.dispose()
