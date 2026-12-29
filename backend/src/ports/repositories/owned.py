from abc import abstractmethod
from uuid import UUID

from ports.repositories.crud import CrudRepositoryInterface


class UserOwnedRepositoryInterface[EntityT](CrudRepositoryInterface[EntityT]):
    @abstractmethod
    async def list_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[EntityT]: ...

    @abstractmethod
    async def count_by_user(self, user_id: UUID) -> int: ...

    @abstractmethod
    async def find_by_id_for_user(
        self, record_id: UUID, user_id: UUID
    ) -> EntityT | None: ...
