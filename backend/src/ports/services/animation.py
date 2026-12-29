from abc import abstractmethod
from uuid import UUID

from domain.entities import Animation
from ports.services.owned import UserOwnedServiceInterface


class AnimationServiceInterface(UserOwnedServiceInterface[Animation]):
    @abstractmethod
    async def list_public_by_character(
        self,
        character_id: UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[Animation]: ...

    @abstractmethod
    async def get_public(self, animation_id: UUID) -> Animation: ...
