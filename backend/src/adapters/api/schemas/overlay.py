from datetime import datetime
from uuid import UUID

from adapters.api.schemas.animation import AnimationSchema
from adapters.api.schemas.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.character import CharacterSchema
from adapters.api.schemas.fields import BoolField, OverlayTokenField


class OverlayCreateSchema(ApiSchema):
    user_id: UUID
    character_id: UUID
    token: OverlayTokenField | None = None
    is_active: BoolField = True


class UserOverlayCreateSchema(ApiSchema):
    character_id: UUID
    token: OverlayTokenField | None = None
    is_active: BoolField = True


class OverlayUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset({"token", "is_active"})

    token: OverlayTokenField | None = None
    is_active: BoolField | None = None


class OverlaySchema(ApiSchema):
    id: UUID
    user_id: UUID
    character_id: UUID
    token: OverlayTokenField
    is_active: bool
    created_at: datetime | None
    updated_at: datetime | None


class PublicOverlaySchema(ApiSchema):
    id: UUID
    character_id: UUID
    is_active: bool
    character: CharacterSchema
    animations: list[AnimationSchema]
