from abc import abstractmethod
from uuid import UUID

from domain.entities import LiveTrigger
from domain.enums import LiveEventType, LivePlatform
from ports.repositories.owned import UserOwnedRepositoryInterface


class LiveTriggerRepositoryInterface(UserOwnedRepositoryInterface[LiveTrigger]):
    @abstractmethod
    async def find_matching(
        self,
        character_id: UUID,
        platform: LivePlatform,
        event_type: LiveEventType,
        event_key: str,
    ) -> LiveTrigger | None: ...

    @abstractmethod
    async def list_by_character(
        self, character_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[LiveTrigger]: ...
