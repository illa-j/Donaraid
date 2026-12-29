from abc import abstractmethod
from uuid import UUID

from domain.entities import Animation
from ports.repositories.crud import CrudRepositoryInterface


class AnimationRepositoryInterface(CrudRepositoryInterface[Animation]):
    @abstractmethod
    async def list_by_character(
        self, character_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Animation]: ...

    @abstractmethod
    async def find_by_id_for_user(
        self, animation_id: UUID, user_id: UUID
    ) -> Animation | None: ...
