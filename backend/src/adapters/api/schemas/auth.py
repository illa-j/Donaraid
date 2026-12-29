from pydantic import Field, model_validator

from adapters.api.schemas.base import ApiSchema
from adapters.api.schemas.fields import (
    AdminUsernameField,
    LanguageCodeField,
    NonNegativeBigInt,
    PasswordField,
    PositiveBigInt,
    TelegramHashField,
    Text255Field,
    Url512Field,
    UsernameField,
)


class TokenResponseSchema(ApiSchema):
    access_token: str = Field(min_length=1, max_length=8192)
    refresh_token: str = Field(min_length=1, max_length=8192)


class AdminLoginSchema(ApiSchema):
    username: AdminUsernameField
    password: str = Field(min_length=1, max_length=128)


class RefreshTokenSchema(ApiSchema):
    refresh_token: str = Field(
        min_length=1, max_length=8192, pattern=r"^\S+$"
    )


class ChangePasswordSchema(ApiSchema):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: PasswordField

    @model_validator(mode="after")
    def validate_new_password(self) -> "ChangePasswordSchema":
        if self.new_password == self.current_password:
            raise ValueError("New password must differ from the current password")
        return self


class GoogleAuthSchema(ApiSchema):
    credential: str = Field(
        min_length=1, max_length=4096, pattern=r"^\S+$"
    )


class TelegramAuthSchema(ApiSchema):
    id: PositiveBigInt
    first_name: Text255Field
    last_name: Text255Field | None = None
    username: UsernameField | None = None
    language_code: LanguageCodeField | None = None
    photo_url: Url512Field | None = None
    auth_date: NonNegativeBigInt
    hash: TelegramHashField
