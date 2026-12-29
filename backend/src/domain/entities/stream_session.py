from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from domain.enums import LivePlatform, StreamStatus


@dataclass
class StreamSession:
    id: UUID
    user_id: UUID
    channel_id: UUID
    overlay_id: UUID
    character_id: UUID
    platform: LivePlatform
    status: StreamStatus = StreamStatus.SCHEDULED
    external_stream_id: str | None = None
    title: str | None = None
    started_at: datetime | None = None
    ended_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
