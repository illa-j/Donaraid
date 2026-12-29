from datetime import datetime
from uuid import UUID

from pydantic import Field

from adapters.api.schemas.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.character import CharacterSchema
from adapters.api.schemas.fields import BoolField, DescriptionField, NameField


class CollectionCreateSchema(ApiSchema):
    user_id: UUID
    name: NameField
    description: DescriptionField | None = None
    is_public: BoolField = False


class UserCollectionCreateSchema(ApiSchema):
    name: NameField
    description: DescriptionField | None = None
    is_public: BoolField = False


class CollectionUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset({"name", "is_public"})

    name: NameField | None = None
    description: DescriptionField | None = None
    is_public: BoolField | None = None


class CollectionSchema(ApiSchema):
    id: UUID
    user_id: UUID
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    is_public: bool
    created_at: datetime | None
    updated_at: datetime | None


class PublicCollectionSchema(CollectionSchema):
    characters: list[CharacterSchema]
