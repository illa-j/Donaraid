from abc import abstractmethod
from uuid import UUID

from domain.entities import Animation
from ports.repositories.owned import UserOwnedRepositoryInterface


class AnimationRepositoryInterface(UserOwnedRepositoryInterface[Animation]):
    @abstractmethod
    async def list_by_character(
        self, character_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Animation]: ...

    @abstractmethod
    async def find_public_by_id(
        self, animation_id: UUID
    ) -> Animation | None: ...
