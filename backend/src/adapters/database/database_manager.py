from __future__ import annotations

from collections.abc import Sequence
from typing import Any, cast

from sqlalchemy.engine import CursorResult
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.ext.asyncio import AsyncSession

from domain.exceptions import DatabaseError
from ports.repositories import UnitOfWorkInterface


class DatabaseManager(UnitOfWorkInterface):
    def __init__(self, db: AsyncSession) -> None:
        self._db = db

    @property
    def db(self) -> AsyncSession:
        return self._db

    async def commit(self) -> None:
        try:
            await self._db.commit()
        except SQLAlchemyError as exc:
            raise DatabaseError("Failed to commit transaction", cause=exc) from exc

    async def rollback(self) -> None:
        try:
            await self._db.rollback()
        except SQLAlchemyError as exc:
            raise DatabaseError("Failed to rollback transaction", cause=exc) from exc

    def add(self, instance: Any) -> None:
        self._db.add(instance)

    async def delete(self, instance: Any) -> None:
        await self._db.delete(instance)

    async def execute(self, statement: Any) -> CursorResult[Any]:
        return cast("CursorResult[Any]", await self._db.execute(statement))

    async def scalar(self, statement: Any) -> Any:
        return await self._db.scalar(statement)

    async def get(self, entity: Any, ident: Any) -> Any:
        return await self._db.get(entity, ident)

    async def scalars(self, statement: Any) -> Any:
        return await self._db.scalars(statement)

    async def refresh(
        self, instance: Any, attribute_names: Sequence[str] | None = None
    ) -> None:
        await self._db.refresh(instance, attribute_names=attribute_names)

    async def flush(self) -> None:
        await self._db.flush()
