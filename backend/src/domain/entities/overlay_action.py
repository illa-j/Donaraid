from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from domain.enums import OverlayActionStatus


@dataclass
class OverlayAction:
    id: UUID
    overlay_id: UUID
    event_id: UUID | None
    trigger_id: UUID | None
    animation_id: UUID | None
    line: str | None
    priority: int = 0
    status: OverlayActionStatus = OverlayActionStatus.QUEUED
    expires_at: datetime | None = None
    delivered_at: datetime | None = None
    played_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
