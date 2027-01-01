from typing import Annotated

from pydantic import AfterValidator, Field

from adapters.api.schemas.common.fields.validators import (
    validate_admin_username,
    validate_email,
    validate_single_line,
    validate_url_512,
    validate_url_1024,
)
from domain.constants.generation import (
    CLIP_NAME_PATTERN,
    DEFAULT_MAX_CLIP_NAME_LENGTH,
)
from domain.validators import AuthValidator

NameField = Annotated[
    str,
    Field(min_length=1, max_length=100),
    AfterValidator(validate_single_line),
]
Text255Field = Annotated[
    str,
    Field(min_length=1, max_length=255),
    AfterValidator(validate_single_line),
]
UsernameField = Annotated[
    str,
    Field(
        min_length=1,
        max_length=255,
        pattern=r"^[A-Za-z0-9_-]+$",
    ),
]
LanguageCodeField = Annotated[
    str,
    Field(
        min_length=2,
        max_length=10,
        pattern=r"^[a-z]{2,3}(?:[-_][A-Za-z0-9]{2,8})*$",
    ),
]
DescriptionField = Annotated[str, Field(min_length=1, max_length=500)]
UrlField = Annotated[
    str,
    Field(min_length=7, max_length=1024),
    AfterValidator(validate_url_1024),
]
Url512Field = Annotated[
    str,
    Field(min_length=7, max_length=512),
    AfterValidator(validate_url_512),
]
EmailField = Annotated[
    str,
    Field(min_length=5, max_length=320),
    AfterValidator(validate_email),
]
AdminUsernameField = Annotated[
    str,
    Field(min_length=2, max_length=100),
    AfterValidator(validate_admin_username),
]
PasswordField = Annotated[
    str,
    Field(min_length=8, max_length=128),
    AfterValidator(AuthValidator.validate_password_strength),
]
OverlayTokenField = Annotated[
    str,
    Field(
        min_length=32,
        max_length=64,
        pattern=r"^[A-Za-z0-9_-]+$",
    ),
]
TelegramHashField = Annotated[
    str,
    Field(pattern=r"^[0-9a-f]{64}$"),
]
CurrencyField = Annotated[
    str,
    Field(min_length=3, max_length=8, pattern=r"^[A-Z0-9]{3,8}$"),
]
ClipNameField = Annotated[
    str,
    Field(
        min_length=1,
        max_length=DEFAULT_MAX_CLIP_NAME_LENGTH,
        pattern=CLIP_NAME_PATTERN,
    ),
]
