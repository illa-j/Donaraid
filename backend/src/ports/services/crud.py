from abc import ABC, abstractmethod
from uuid import UUID


class ReadOnlyCrudServiceInterface[EntityT](ABC):
    @abstractmethod
    async def get(self, record_id: UUID) -> EntityT: ...

    @abstractmethod
    async def list(self, skip: int = 0, limit: int = 100) -> list[EntityT]: ...

    @abstractmethod
    async def count(self) -> int: ...


class CrudServiceInterface[EntityT](ReadOnlyCrudServiceInterface[EntityT]):
    @abstractmethod
    async def create(self, entity: EntityT) -> EntityT: ...

    @abstractmethod
    async def update(self, record_id: UUID, **fields: object) -> EntityT: ...

    @abstractmethod
    async def delete(self, record_id: UUID) -> None: ...
