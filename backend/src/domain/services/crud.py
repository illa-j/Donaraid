from typing import TypeVar
from uuid import UUID

from domain.exceptions import NotFoundError
from ports.repositories import CrudRepositoryInterface, UnitOfWorkInterface
from ports.services import CrudServiceInterface, ReadOnlyCrudServiceInterface

EntityT = TypeVar("EntityT")


class ReadOnlyCrudService[EntityT](ReadOnlyCrudServiceInterface[EntityT]):
    repository: CrudRepositoryInterface[EntityT]

    def __init__(
        self,
        repository: CrudRepositoryInterface[EntityT],
        uow: UnitOfWorkInterface,
    ) -> None:
        self.repository = repository
        self.uow = uow

    def _not_found_error(self) -> NotFoundError:
        name = type(self).__name__.removesuffix("Service")
        return NotFoundError(f"{name} not found")

    async def get(self, record_id: UUID) -> EntityT:
        entity = await self.repository.get_by_id(record_id)
        if entity is None:
            raise self._not_found_error()
        return entity

    async def list(self, skip: int = 0, limit: int = 100) -> list[EntityT]:
        return await self.repository.list(skip=skip, limit=limit)

    async def count(self) -> int:
        return await self.repository.count()


class CrudService[EntityT](ReadOnlyCrudService[EntityT], CrudServiceInterface[EntityT]):
    async def create(self, entity: EntityT) -> EntityT:
        try:
            result = await self.repository.create(entity)
            await self.uow.commit()
            return result
        except Exception:
            await self.uow.rollback()
            raise

    async def update(self, record_id: UUID, **fields: object) -> EntityT:
        entity = await self.get(record_id)
        try:
            result = await self.repository.update(entity, **fields)
            await self.uow.commit()
            return result
        except Exception:
            await self.uow.rollback()
            raise

    async def delete(self, record_id: UUID) -> None:
        try:
            deleted = await self.repository.delete(record_id)
            if not deleted:
                raise self._not_found_error()
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
