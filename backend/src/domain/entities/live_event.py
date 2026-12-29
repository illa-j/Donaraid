from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from uuid import UUID

from domain.enums import (
    LiveEventStatus,
    LiveEventType,
    LivePlatform,
)


@dataclass
class LiveEvent:
    id: UUID
    session_id: UUID
    platform: LivePlatform
    event_type: LiveEventType
    event_key: str
    event_name: str
    occurred_at: datetime
    external_event_id: str | None = None
    actor_external_id: str | None = None
    actor_username: str | None = None
    actor_display_name: str | None = None
    quantity: int | None = None
    coin_value: int | None = None
    amount: Decimal | None = None
    currency: str | None = None
    trigger_id: UUID | None = None
    status: LiveEventStatus = LiveEventStatus.RECEIVED
    processed_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
