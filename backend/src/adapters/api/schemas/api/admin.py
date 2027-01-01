from datetime import datetime
from uuid import UUID

from pydantic import Field

from adapters.api.schemas.common.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.common.fields import (
    AdminUsernameField,
    BoolField,
    PasswordField,
)


class AdminCreateSchema(ApiSchema):
    username: AdminUsernameField
    password: PasswordField
    is_owner: BoolField = False


class AdminUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset({"username", "password", "is_owner"})

    username: AdminUsernameField | None = None
    password: PasswordField | None = None
    is_owner: BoolField | None = None


class AdminSchema(ApiSchema):
    id: UUID
    username: str = Field(min_length=2, max_length=100)
    is_owner: bool
    created_at: datetime | None
    updated_at: datetime | None
