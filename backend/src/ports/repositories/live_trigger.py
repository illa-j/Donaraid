from abc import abstractmethod
from uuid import UUID

from domain.entities import LiveTrigger
from domain.enums import LiveEventType, LivePlatform
from ports.repositories.crud import CrudRepositoryInterface


class LiveTriggerRepositoryInterface(CrudRepositoryInterface[LiveTrigger]):
    @abstractmethod
    async def find_matching(
        self,
        character_id: UUID,
        platform: LivePlatform,
        event_type: LiveEventType,
        event_key: str,
    ) -> LiveTrigger | None: ...

    @abstractmethod
    async def find_by_id_for_user(
        self, trigger_id: UUID, user_id: UUID
    ) -> LiveTrigger | None: ...

    @abstractmethod
    async def list_by_character(
        self, character_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[LiveTrigger]: ...

    @abstractmethod
    async def list_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[LiveTrigger]: ...
