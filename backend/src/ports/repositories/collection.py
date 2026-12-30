from abc import abstractmethod
from uuid import UUID

from domain.entities import Character, Collection
from ports.repositories.owned import UserOwnedRepositoryInterface


class CollectionRepositoryInterface(UserOwnedRepositoryInterface[Collection]):
    @abstractmethod
    async def list_public(
        self, skip: int = 0, limit: int = 100
    ) -> list[Collection]: ...

    @abstractmethod
    async def find_public_by_id(
        self, collection_id: UUID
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

    @abstractmethod
    async def list_public_characters(
        self, collection_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Character]: ...

    @abstractmethod
    async def list_character_ids(
        self, collection_id: UUID
    ) -> list[UUID]: ...

    @abstractmethod
    async def replace_characters(
        self, collection_id: UUID, character_ids: list[UUID]
    ) -> None: ...
