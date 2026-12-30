from abc import abstractmethod
from uuid import UUID

from domain.entities import IncomingLiveEvent, LiveEvent, LiveEventIngestionResult
from domain.enums import LiveEventStatus, LiveEventType
from ports.services import ReadOnlyCrudServiceInterface


class LiveEventServiceInterface(ReadOnlyCrudServiceInterface[LiveEvent]):
    @abstractmethod
    async def ingest(
        self, ingest_token: str, incoming: IncomingLiveEvent
    ) -> LiveEventIngestionResult: ...

    @abstractmethod
    async def ingest_for_overlay(
        self, user_id: UUID, overlay_id: UUID, incoming: IncomingLiveEvent
    ) -> LiveEventIngestionResult: ...

    @abstractmethod
    async def list_for_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        overlay_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> list[LiveEvent]: ...

    @abstractmethod
    async def count_for_user(
        self,
        user_id: UUID,
        overlay_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> int: ...

    @abstractmethod
    async def get_for_user(self, user_id: UUID, event_id: UUID) -> LiveEvent: ...
