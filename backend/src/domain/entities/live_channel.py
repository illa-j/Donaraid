from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from domain.enums import LivePlatform


@dataclass
class LiveChannel:
    id: UUID
    user_id: UUID
    platform: LivePlatform
    external_channel_id: str
    handle: str | None = None
    display_name: str | None = None
    avatar_url: str | None = None
    is_active: bool = True
    connected_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
