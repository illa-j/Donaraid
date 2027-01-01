from datetime import datetime
from uuid import UUID

from adapters.api.schemas.api.animation import AnimationSchema
from adapters.api.schemas.api.character import CharacterSchema
from adapters.api.schemas.common.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.common.fields import BoolField, OverlayTokenField


class UserOverlayCreateSchema(ApiSchema):
    character_id: UUID
    channel_id: UUID
    is_active: BoolField = True


class OverlayCreateSchema(UserOverlayCreateSchema):
    user_id: UUID
    token: OverlayTokenField | None = None


class UserOverlayUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset({"channel_id", "is_active"})

    channel_id: UUID | None = None
    is_active: BoolField | None = None


class OverlayUpdateSchema(UserOverlayUpdateSchema):
    NON_NULLABLE_FIELDS = UserOverlayUpdateSchema.NON_NULLABLE_FIELDS | frozenset(
        {"token"}
    )

    token: OverlayTokenField | None = None


class OverlaySchema(ApiSchema):
    id: UUID
    user_id: UUID
    character_id: UUID
    channel_id: UUID
    token: OverlayTokenField
    ingest_token: str | None = None
    is_active: bool
    created_at: datetime | None
    updated_at: datetime | None


class PublicOverlaySchema(ApiSchema):
    id: UUID
    character_id: UUID
    channel_id: UUID
    is_active: bool
    character: CharacterSchema
    animations: list[AnimationSchema]
