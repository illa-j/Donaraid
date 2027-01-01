from datetime import datetime
from uuid import UUID

from pydantic import Field

from adapters.api.schemas.common.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.common.fields import (
    ClipNameField,
    DescriptionField,
    NameField,
    NonNegativeInt,
    UrlField,
)


class UserAnimationCreateSchema(ApiSchema):
    character_id: UUID
    name: NameField
    file_url: UrlField
    description: DescriptionField | None = None
    duration_ms: NonNegativeInt | None = None
    clip_name: ClipNameField | None = None
    is_loop: bool = False


class AnimationCreateSchema(UserAnimationCreateSchema):
    pass


class UserAnimationUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset({"name", "file_url"})

    name: NameField | None = None
    description: DescriptionField | None = None
    file_url: UrlField | None = None
    duration_ms: NonNegativeInt | None = None
    clip_name: ClipNameField | None = None
    is_loop: bool | None = None


class AnimationUpdateSchema(UserAnimationUpdateSchema):
    pass


class AnimationSchema(ApiSchema):
    id: UUID
    character_id: UUID
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    file_url: str = Field(min_length=7, max_length=1024)
    duration_ms: int | None = Field(default=None, ge=0)
    clip_name: str | None = Field(default=None, max_length=100)
    is_loop: bool = False
    created_at: datetime | None
    updated_at: datetime | None
