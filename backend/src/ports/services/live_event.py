from abc import abstractmethod
from uuid import UUID

from domain.entities import LiveEvent
from domain.enums import LiveEventStatus, LiveEventType
from ports.services.crud import CrudServiceInterface


class LiveEventServiceInterface(CrudServiceInterface[LiveEvent]):
    @abstractmethod
    async def list_for_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        session_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> list[LiveEvent]: ...

    @abstractmethod
    async def count_for_user(
        self,
        user_id: UUID,
        session_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> int: ...

    @abstractmethod
    async def get_for_user(
        self, user_id: UUID, event_id: UUID
    ) -> LiveEvent: ...
