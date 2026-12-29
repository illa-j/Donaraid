from abc import abstractmethod
from uuid import UUID

from domain.entities import Character
from ports.repositories.owned import UserOwnedRepositoryInterface


class CharacterRepositoryInterface(UserOwnedRepositoryInterface[Character]):
    @abstractmethod
    async def list_public(
        self, skip: int = 0, limit: int = 100
    ) -> list[Character]: ...

    @abstractmethod
    async def find_public_by_id(
        self, character_id: UUID
    ) -> Character | None: ...
