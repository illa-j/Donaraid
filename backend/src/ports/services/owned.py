from abc import abstractmethod
from uuid import UUID

from ports.services.crud import CrudServiceInterface


class UserOwnedServiceInterface[EntityT](CrudServiceInterface[EntityT]):
    @abstractmethod
    async def create_for_user(
        self, user_id: UUID, entity: EntityT
    ) -> EntityT: ...

    @abstractmethod
    async def get_for_user(
        self, user_id: UUID, record_id: UUID
    ) -> EntityT: ...

    @abstractmethod
    async def list_for_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[EntityT]: ...

    @abstractmethod
    async def count_for_user(self, user_id: UUID) -> int: ...

    @abstractmethod
    async def update_for_user(
        self, user_id: UUID, record_id: UUID, **fields: object
    ) -> EntityT: ...

    @abstractmethod
    async def delete_for_user(
        self, user_id: UUID, record_id: UUID
    ) -> None: ...
