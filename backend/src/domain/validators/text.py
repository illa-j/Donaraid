import re
from urllib.parse import urlparse

from domain.exceptions import (
    TextValidationError,
    URLValidationError,
    UsernameValidationError,
)


class TextValidator:
    @staticmethod
    def validate_text(
        key: str,
        value: str | None,
        min_length: int = 1,
        max_length: int = 255,
        allow_none: bool = False,
        allow_empty: bool = False,
    ) -> str | None:
        key = key.capitalize()
        if value is None:
            if allow_none:
                return None
            raise TextValidationError(key, "cannot be None.")

        stripped = value.strip()
        if not stripped:
            if allow_empty:
                return ""
            raise TextValidationError(key, "cannot be empty.")

        if len(stripped) < min_length:
            raise TextValidationError(
                key, f"must be at least {min_length} character(s)."
            )
        if len(stripped) > max_length:
            raise TextValidationError(
                key, f"must not exceed {max_length} character(s)."
            )

        return stripped

    @staticmethod
    def validate_username(
        value: str,
        min_length: int = 2,
        max_length: int = 100,
        field_username: str = "Username",
        allow_none: bool = False,
    ) -> str:
        if value is None:
            if allow_none:
                return ""
            raise UsernameValidationError(f"{field_username} cannot be None.")

        stripped = value.strip()
        if not stripped:
            raise UsernameValidationError(f"{field_username} cannot be empty.")

        if len(stripped) < min_length:
            raise UsernameValidationError(
                f"{field_username} must contain at least {min_length} characters."
            )

        if len(stripped) > max_length:
            raise UsernameValidationError(
                f"{field_username} must not exceed {max_length} characters."
            )

        if not re.fullmatch(r"[A-Za-z0-9' -]+", stripped):
            raise UsernameValidationError(
                f"{field_username} may contain only letters, digits, spaces, "
                "apostrophes, and hyphens."
            )

        return stripped

    @staticmethod
    def validate_email(
        value: str | None,
        field_name: str = "Email",
        allow_none: bool = False,
    ) -> str | None:
        field_name = field_name.capitalize()
        if value is None:
            if allow_none:
                return None
            raise TextValidationError(field_name, "cannot be None.")

        stripped = value.strip()
        if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", stripped):
            raise TextValidationError(
                field_name, "must be a valid email address."
            )
        if len(stripped) > 320:
            raise TextValidationError(
                field_name, "must not exceed 320 character(s)."
            )

        return stripped

    @staticmethod
    def validate_slug(
        value: str | None,
        field_name: str = "Slug",
        max_length: int = 255,
        allow_none: bool = False,
    ) -> str | None:
        if value is None:
            if allow_none:
                return None
            raise TextValidationError(field_name, "cannot be None.")

        stripped = value.strip()
        if not stripped:
            if allow_none:
                return None
            raise TextValidationError(field_name, "cannot be empty.")

        if len(stripped) > max_length:
            raise TextValidationError(
                field_name, f"must not exceed {max_length} character(s)."
            )

        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]*", stripped):
            raise TextValidationError(
                field_name,
                "may contain only lowercase letters, digits, hyphens, and underscores.",
            )

        return stripped

    @staticmethod
    def validate_url(
        value: str | None,
        min_length: int = 7,
        max_length: int = 500,
        field_name: str = "URL",
        allow_none: bool = False,
    ) -> str | None:
        if value is None:
            if allow_none:
                return None
            raise URLValidationError(f"{field_name} cannot be None.")

        stripped = value.strip()
        if not stripped:
            if allow_none:
                return None
            raise URLValidationError(f"{field_name} cannot be empty.")

        if not stripped.startswith(("http://", "https://")):
            raise URLValidationError(
                f"{field_name} must start with http:// or https://."
            )

        parsed = urlparse(stripped)
        if "." not in parsed.netloc:
            raise URLValidationError(f"{field_name} must contain a valid domain.")

        length = len(value)
        if length < min_length or length > max_length:
            raise URLValidationError(
                f"{field_name} must be between {min_length} and {max_length} "
                f"characters long (got {length})."
            )
        return stripped
