from datetime import datetime
from uuid import UUID

from pydantic import Field

from adapters.api.schemas.common.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.common.fields import (
    BoolField,
    DescriptionField,
    NameField,
    UrlField,
)


class UserCharacterCreateSchema(ApiSchema):
    name: NameField
    model_url: UrlField
    description: DescriptionField | None = None
    preview_url: UrlField | None = None
    is_public: BoolField = False


class CharacterCreateSchema(UserCharacterCreateSchema):
    user_id: UUID


class UserCharacterUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset({"name", "model_url", "is_public"})

    name: NameField | None = None
    description: DescriptionField | None = None
    model_url: UrlField | None = None
    preview_url: UrlField | None = None
    is_public: BoolField | None = None


class CharacterUpdateSchema(UserCharacterUpdateSchema):
    pass


class CharacterSchema(ApiSchema):
    id: UUID
    user_id: UUID
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    model_url: str = Field(min_length=7, max_length=1024)
    preview_url: str | None = Field(default=None, max_length=1024)
    rig_fbx_url: str | None = Field(default=None, max_length=1024)
    rigged_model_url: str | None = Field(default=None, max_length=1024)
    is_rigged: bool = False
    is_public: bool
    created_at: datetime | None
    updated_at: datetime | None
