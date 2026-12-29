from abc import abstractmethod
from datetime import datetime
from uuid import UUID

from domain.entities import StreamSession
from domain.enums import LivePlatform, StreamStatus
from ports.repositories.owned import UserOwnedRepositoryInterface


class StreamSessionRepositoryInterface(UserOwnedRepositoryInterface[StreamSession]):
    @abstractmethod
    async def find_active_for_overlay(
        self, overlay_id: UUID
    ) -> StreamSession | None: ...

    @abstractmethod
    async def find_by_external_stream_id(
        self, platform: LivePlatform, external_stream_id: str
    ) -> StreamSession | None: ...

    @abstractmethod
    async def update_status(
        self,
        session_id: UUID,
        status: StreamStatus,
        *,
        started_at: datetime | None = None,
        ended_at: datetime | None = None,
    ) -> StreamSession | None: ...
