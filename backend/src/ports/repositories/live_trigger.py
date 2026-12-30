from abc import abstractmethod
from uuid import UUID

from domain.entities import LiveTrigger
from domain.enums import LiveEventType, LivePlatform
from ports.repositories import UserOwnedRepositoryInterface


class LiveTriggerRepositoryInterface(UserOwnedRepositoryInterface[LiveTrigger]):
    @abstractmethod
    async def find_all_matching(
        self,
        user_id: UUID,
        character_id: UUID,
        platform: LivePlatform,
        event_type: LiveEventType,
        event_key: str,
    ) -> list[LiveTrigger]: ...

    @abstractmethod
    async def list_by_character(
        self, character_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[LiveTrigger]: ...
