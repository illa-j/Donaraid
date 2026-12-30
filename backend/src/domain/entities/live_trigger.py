from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from domain.enums import LiveEventType, LivePlatform


@dataclass
class LiveTrigger:
    id: UUID
    user_id: UUID
    character_id: UUID
    platform: LivePlatform
    event_type: LiveEventType
    event_key: str
    event_name: str
    animation_id: UUID | None = None
    line: str | None = None
    queue_ttl_seconds: int = 60
    priority: int = 0
    is_enabled: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None
