from datetime import datetime
from uuid import UUID

from pydantic import AwareDatetime, Field, model_validator

from adapters.api.schemas.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.fields import (
    BoolField,
    EmailField,
    LanguageCodeField,
    PositiveBigInt,
    Text255Field,
    Url512Field,
    UsernameField,
)


class UserCreateSchema(ApiSchema):
    first_name: Text255Field
    telegram_id: PositiveBigInt | None = None
    google_sub: Text255Field | None = None
    google_email: EmailField | None = None
    username: UsernameField | None = None
    last_name: Text255Field | None = None
    language_code: LanguageCodeField | None = None
    photo_url: Url512Field | None = None
    is_blocked: BoolField = False
    last_active_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_identity(self) -> "UserCreateSchema":
        if self.telegram_id is None and self.google_sub is None:
            raise ValueError(
                "At least one sign-in method (telegram_id or google_sub) "
                "is required"
            )
        if self.google_email is not None and self.google_sub is None:
            raise ValueError("google_email requires google_sub to be set")
        return self


class UserUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset({"first_name"})

    first_name: Text255Field | None = None
    telegram_id: PositiveBigInt | None = None
    google_sub: Text255Field | None = None
    google_email: EmailField | None = None
    username: UsernameField | None = None
    last_name: Text255Field | None = None
    language_code: LanguageCodeField | None = None
    photo_url: Url512Field | None = None
    last_active_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_identity_not_cleared(self) -> "UserUpdateSchema":
        fields = self.model_fields_set
        if {"telegram_id", "google_sub"} <= fields:
            if self.telegram_id is None and self.google_sub is None:
                raise ValueError(
                    "At least one sign-in method must remain linked"
                )
        if (
            "google_sub" in fields
            and self.google_sub is None
            and self.google_email is not None
        ):
            raise ValueError("google_email cannot be set without google_sub")
        return self


class UserProfileUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset({"first_name"})

    first_name: Text255Field | None = None
    last_name: Text255Field | None = None
    username: UsernameField | None = None
    language_code: LanguageCodeField | None = None
    photo_url: Url512Field | None = None


class UserSchema(ApiSchema):
    id: UUID
    telegram_id: int | None = None
    google_sub: str | None = None
    google_email: str | None = None
    username: str | None = None
    first_name: str = Field(min_length=1, max_length=255)
    last_name: str | None = None
    language_code: str | None = None
    photo_url: str | None = None
    is_blocked: bool
    last_active_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
