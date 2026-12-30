from abc import abstractmethod
from uuid import UUID

from domain.entities import Character, Collection
from ports.services.owned import UserOwnedServiceInterface


class CollectionServiceInterface(UserOwnedServiceInterface[Collection]):
    @abstractmethod
    async def list_public(
        self, skip: int = 0, limit: int = 100
    ) -> list[Collection]: ...

    @abstractmethod
    async def get_public(self, collection_id: UUID) -> Collection: ...

    @abstractmethod
    async def list_public_characters(
        self, collection_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Character]: ...

    @abstractmethod
    async def add_character(
        self, collection_id: UUID, character_id: UUID
    ) -> Collection: ...

    @abstractmethod
    async def remove_character(
        self, collection_id: UUID, character_id: UUID
    ) -> Collection: ...

    @abstractmethod
    async def add_character_for_user(
        self, user_id: UUID, collection_id: UUID, character_id: UUID
    ) -> Collection: ...

    @abstractmethod
    async def remove_character_for_user(
        self, user_id: UUID, collection_id: UUID, character_id: UUID
    ) -> Collection: ...
