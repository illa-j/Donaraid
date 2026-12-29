from abc import abstractmethod
from uuid import UUID

from domain.entities import Character
from ports.services.owned import UserOwnedServiceInterface


class CharacterServiceInterface(UserOwnedServiceInterface[Character]):
    @abstractmethod
    async def list_public(
        self, skip: int = 0, limit: int = 100
    ) -> list[Character]: ...

    @abstractmethod
    async def get_public(self, character_id: UUID) -> Character: ...
