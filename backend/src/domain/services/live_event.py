from uuid import UUID

from domain.entities import LiveEvent
from domain.enums import LiveEventStatus, LiveEventType
from domain.exceptions import NotFoundError
from domain.services.crud import CrudService
from ports.repositories import LiveEventRepositoryInterface
from ports.services import LiveEventServiceInterface


class LiveEventService(
    CrudService[LiveEvent], LiveEventServiceInterface
):
    repository: LiveEventRepositoryInterface

    async def list_for_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        session_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> list[LiveEvent]:
        return await self.repository.list_by_user(
            user_id,
            skip=skip,
            limit=limit,
            session_id=session_id,
            status=status,
            event_type=event_type,
        )

    async def count_for_user(
        self,
        user_id: UUID,
        session_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> int:
        return await self.repository.count_by_user(
            user_id,
            session_id=session_id,
            status=status,
            event_type=event_type,
        )

    async def get_for_user(
        self, user_id: UUID, event_id: UUID
    ) -> LiveEvent:
        event = await self.repository.find_by_id_for_user(event_id, user_id)
        if event is None:
            raise NotFoundError("Live event not found")
        return event
