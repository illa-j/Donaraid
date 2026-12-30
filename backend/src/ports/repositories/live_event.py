from abc import abstractmethod
from datetime import datetime
from uuid import UUID

from domain.entities import LiveEvent
from domain.enums import LiveEventStatus, LiveEventType
from ports.repositories.crud import CrudRepositoryInterface


class LiveEventRepositoryInterface(CrudRepositoryInterface[LiveEvent]):
    @abstractmethod
    async def find_by_external_event_id(
        self, session_id: UUID, external_event_id: str
    ) -> LiveEvent | None: ...

    @abstractmethod
    async def list_by_session(
        self,
        session_id: UUID,
        skip: int = 0,
        limit: int = 100,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> list[LiveEvent]: ...

    @abstractmethod
    async def list_by_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        session_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> list[LiveEvent]: ...

    @abstractmethod
    async def count_by_user(
        self,
        user_id: UUID,
        session_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> int: ...

    @abstractmethod
    async def find_by_id_for_user(
        self, event_id: UUID, user_id: UUID
    ) -> LiveEvent | None: ...

    @abstractmethod
    async def transition_status(
        self,
        event_id: UUID,
        *,
        allowed_from: tuple[LiveEventStatus, ...],
        to_status: LiveEventStatus,
        processed_at: datetime | None = None,
    ) -> bool: ...

    @abstractmethod
    async def set_trigger(
        self, event_id: UUID, trigger_id: UUID | None
    ) -> bool: ...
