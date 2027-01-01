from datetime import datetime
from uuid import UUID

from pydantic import Field

from adapters.api.schemas.api.character import CharacterSchema
from adapters.api.schemas.common.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.common.fields import BoolField, DescriptionField, NameField


class UserCollectionCreateSchema(ApiSchema):
    name: NameField
    description: DescriptionField | None = None
    is_public: BoolField = False


class CollectionCreateSchema(UserCollectionCreateSchema):
    user_id: UUID


class UserCollectionUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset({"name", "is_public", "character_ids"})

    name: NameField | None = None
    description: DescriptionField | None = None
    is_public: BoolField | None = None
    character_ids: list[UUID] | None = None


class CollectionUpdateSchema(UserCollectionUpdateSchema):
    pass


class CollectionSchema(ApiSchema):
    id: UUID
    user_id: UUID
    name: str = Field(min_length=1, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    is_public: bool
    character_ids: list[UUID] = Field(default_factory=list)
    created_at: datetime | None
    updated_at: datetime | None


class PublicCollectionSchema(CollectionSchema):
    characters: list[CharacterSchema]
