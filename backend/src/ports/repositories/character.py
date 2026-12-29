from abc import abstractmethod
from uuid import UUID

from domain.entities import Character
from ports.repositories.crud import CrudRepositoryInterface


class CharacterRepositoryInterface(CrudRepositoryInterface[Character]):
    @abstractmethod
    async def list_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Character]: ...

    @abstractmethod
    async def list_public(
        self, skip: int = 0, limit: int = 100
    ) -> list[Character]: ...

    @abstractmethod
    async def find_by_id_for_user(
        self, character_id: UUID, user_id: UUID
    ) -> Character | None: ...
