from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from domain.enums import LiveEventType


@dataclass(frozen=True)
class LiveExtensionCatalogItem:
    event_type: LiveEventType
    event_key: str
    event_name: str
    aliases: tuple[str, ...] = ()
    coin_value: int | None = None


@dataclass
class ExtensionPairingCode:
    code: str
    expires_at: datetime


@dataclass
class ExtensionPairingPayload:
    user_id: UUID
    overlay_id: UUID


@dataclass
class ExtensionPairingResult:
    token: str
    connection: LiveExtensionConnection


@dataclass
class LiveExtensionConnection:
    id: UUID
    user_id: UUID
    overlay_id: UUID
    token_hash: str
    name: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    last_used_at: datetime | None = None
    revoked_at: datetime | None = None

    @property
    def is_active(self) -> bool:
        return self.revoked_at is None
