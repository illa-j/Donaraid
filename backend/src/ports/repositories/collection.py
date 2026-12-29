from abc import abstractmethod
from uuid import UUID

from domain.entities import Character, Collection
from ports.repositories.crud import CrudRepositoryInterface


class CollectionRepositoryInterface(CrudRepositoryInterface[Collection]):
    @abstractmethod
    async def list_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Collection]: ...

    @abstractmethod
    async def list_public(
        self, skip: int = 0, limit: int = 100
    ) -> list[Collection]: ...

    @abstractmethod
    async def find_by_id_for_user(
        self, collection_id: UUID, user_id: UUID
    ) -> Collection | None: ...

    @abstractmethod
    async def add_character(self, collection_id: UUID, character_id: UUID) -> bool: ...

    @abstractmethod
    async def remove_character(
        self, collection_id: UUID, character_id: UUID
    ) -> bool: ...

    @abstractmethod
    async def list_characters(
        self, collection_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Character]: ...
