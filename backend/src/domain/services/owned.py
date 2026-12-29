from typing import TypeVar
from uuid import UUID

from domain.services.crud import CrudService
from ports.repositories import (
    UnitOfWorkInterface,
    UserOwnedRepositoryInterface,
)
from ports.services import UserOwnedServiceInterface

EntityT = TypeVar("EntityT")


class UserOwnedService(
    CrudService[EntityT], UserOwnedServiceInterface[EntityT]
):
    repository: UserOwnedRepositoryInterface[EntityT]

    def __init__(
        self,
        repository: UserOwnedRepositoryInterface[EntityT],
        uow: UnitOfWorkInterface,
    ) -> None:
        super().__init__(repository, uow)

    async def validate_create(self, entity: EntityT) -> None:
        return None

    async def validate_user_create(
        self, user_id: UUID, entity: EntityT
    ) -> None:
        return None

    async def validate_update(
        self, entity: EntityT, fields: dict[str, object]
    ) -> None:
        return None

    async def create(self, entity: EntityT) -> EntityT:
        await self.validate_create(entity)
        return await super().create(entity)

    async def create_for_user(
        self, user_id: UUID, entity: EntityT
    ) -> EntityT:
        if hasattr(entity, "user_id"):
            setattr(entity, "user_id", user_id)
        await self.validate_user_create(user_id, entity)
        return await self.create(entity)

    async def get_for_user(
        self, user_id: UUID, record_id: UUID
    ) -> EntityT:
        entity = await self.repository.find_by_id_for_user(
            record_id, user_id
        )
        if entity is None:
            raise self._not_found_error()
        return entity

    async def list_for_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[EntityT]:
        return await self.repository.list_by_user(
            user_id, skip=skip, limit=limit
        )

    async def count_for_user(self, user_id: UUID) -> int:
        return await self.repository.count_by_user(user_id)

    async def update(
        self, record_id: UUID, **fields: object
    ) -> EntityT:
        entity = await self.get(record_id)
        await self.validate_update(entity, fields)
        return await self._persist_update(entity, **fields)

    async def update_for_user(
        self, user_id: UUID, record_id: UUID, **fields: object
    ) -> EntityT:
        entity = await self.get_for_user(user_id, record_id)
        await self.validate_update(entity, fields)
        return await self._persist_update(entity, **fields)

    async def delete_for_user(
        self, user_id: UUID, record_id: UUID
    ) -> None:
        await self.get_for_user(user_id, record_id)
        await super().delete(record_id)

    async def _persist_update(
        self, entity: EntityT, **fields: object
    ) -> EntityT:
        try:
            result = await self.repository.update(entity, **fields)
            await self.uow.commit()
            return result
        except Exception:
            await self.uow.rollback()
            raise
