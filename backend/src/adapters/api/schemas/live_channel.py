from datetime import datetime
from uuid import UUID

from pydantic import Field

from adapters.api.schemas.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.fields import BoolField, Text255Field, UrlField
from domain.enums import LivePlatform


class LiveChannelCreateSchema(ApiSchema):
    user_id: UUID
    platform: LivePlatform
    external_channel_id: Text255Field
    handle: Text255Field | None = None
    display_name: Text255Field | None = None
    avatar_url: UrlField | None = None
    is_active: BoolField = True


class UserLiveChannelCreateSchema(ApiSchema):
    platform: LivePlatform
    external_channel_id: Text255Field
    handle: Text255Field | None = None
    display_name: Text255Field | None = None
    avatar_url: UrlField | None = None
    is_active: BoolField = True


class LiveChannelUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset(
        {"platform", "external_channel_id", "is_active"}
    )

    platform: LivePlatform | None = None
    external_channel_id: Text255Field | None = None
    handle: Text255Field | None = None
    display_name: Text255Field | None = None
    avatar_url: UrlField | None = None
    is_active: BoolField | None = None


class LiveChannelSchema(ApiSchema):
    id: UUID
    user_id: UUID
    platform: LivePlatform
    external_channel_id: str = Field(min_length=1, max_length=255)
    handle: str | None = Field(default=None, max_length=255)
    display_name: str | None = Field(default=None, max_length=255)
    avatar_url: str | None = Field(default=None, max_length=1024)
    is_active: bool
    connected_at: datetime | None
    created_at: datetime | None
    updated_at: datetime | None
