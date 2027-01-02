from datetime import datetime
from uuid import UUID

from pydantic import Field

from adapters.api.schemas.common.base import ApiSchema
from domain.entities import (
    ExtensionPairingCode,
    ExtensionPairingResult,
    LiveExtensionCatalogItem,
    LiveExtensionConnection,
)
from domain.enums import LiveEventType


class LiveExtensionPairingCodeCreateSchema(ApiSchema):
    overlay_id: UUID


class LiveExtensionPairingCodeSchema(ApiSchema):
    code: str
    expires_at: datetime

    @classmethod
    def from_entity(
        cls, pairing: ExtensionPairingCode
    ) -> LiveExtensionPairingCodeSchema:
        return cls(code=pairing.code, expires_at=pairing.expires_at)


class LiveExtensionConnectionSchema(ApiSchema):
    id: UUID
    overlay_id: UUID
    name: str | None = Field(default=None, max_length=255)
    is_active: bool
    created_at: datetime | None = None
    last_used_at: datetime | None = None
    revoked_at: datetime | None = None

    @classmethod
    def from_entity(
        cls, connection: LiveExtensionConnection
    ) -> LiveExtensionConnectionSchema:
        return cls(
            id=connection.id,
            overlay_id=connection.overlay_id,
            name=connection.name,
            is_active=connection.is_active,
            created_at=connection.created_at,
            last_used_at=connection.last_used_at,
            revoked_at=connection.revoked_at,
        )


class LiveExtensionCatalogItemSchema(ApiSchema):
    event_type: LiveEventType
    event_key: str = Field(min_length=1, max_length=100)
    event_name: str = Field(min_length=1, max_length=100)
    aliases: list[str] = Field(default_factory=list)
    coin_value: int | None = Field(default=None, ge=0)

    @classmethod
    def from_item(
        cls, item: LiveExtensionCatalogItem
    ) -> LiveExtensionCatalogItemSchema:
        return cls(
            event_type=item.event_type,
            event_key=item.event_key,
            event_name=item.event_name,
            aliases=list(item.aliases),
            coin_value=item.coin_value,
        )


class LiveExtensionPairRequestSchema(ApiSchema):
    code: str = Field(min_length=1, max_length=32)
    device_name: str | None = Field(default=None, max_length=255)


class LiveExtensionPairSchema(ApiSchema):
    token: str
    connection: LiveExtensionConnectionSchema
    catalog: list[LiveExtensionCatalogItemSchema]

    @classmethod
    def from_result(
        cls,
        result: ExtensionPairingResult,
        catalog: list[LiveExtensionCatalogItemSchema],
    ) -> LiveExtensionPairSchema:
        return cls(
            token=result.token,
            connection=LiveExtensionConnectionSchema.from_entity(result.connection),
            catalog=catalog,
        )


__all__ = [
    "LiveExtensionCatalogItemSchema",
    "LiveExtensionConnectionSchema",
    "LiveExtensionPairRequestSchema",
    "LiveExtensionPairSchema",
    "LiveExtensionPairingCodeCreateSchema",
    "LiveExtensionPairingCodeSchema",
]
