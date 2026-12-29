import re
from urllib.parse import urlparse

from domain.exceptions import TextValidationError, URLValidationError
from domain.validators import TextValidator

_CONTROL_CHARS = re.compile(r"[\x00-\x1f\x7f]")
_EMAIL_LOCAL = re.compile(r"^[A-Za-z0-9.!#$%&'*+/=?^_`{|}~-]+$")
_EMAIL_LABEL = re.compile(r"^[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?$")
_EMAIL_TLD = re.compile(r"^[A-Za-z]{2,63}$")


def validate_single_line(value: str) -> str:
    if _CONTROL_CHARS.search(value):
        raise ValueError("must not contain control characters")
    return value


def _validate_url(value: str, *, max_length: int) -> str:
    result = TextValidator.validate_url(value, max_length=max_length) or ""
    if _CONTROL_CHARS.search(result) or any(
        character.isspace() for character in result
    ):
        raise URLValidationError(
            "URL must not contain whitespace or control characters."
        )
    parsed = urlparse(result)
    if parsed.username is not None or parsed.password is not None:
        raise URLValidationError("URL must not contain credentials.")
    if not parsed.hostname or "." not in parsed.hostname:
        raise URLValidationError("URL must contain a valid domain.")
    try:
        parsed.port
    except ValueError as exc:
        raise URLValidationError("URL contains an invalid port.") from exc
    return result


def validate_url_1024(value: str) -> str:
    return _validate_url(value, max_length=1024)


def validate_url_512(value: str) -> str:
    return _validate_url(value, max_length=512)


def validate_email(value: str) -> str:
    result = TextValidator.validate_email(value) or ""
    if _CONTROL_CHARS.search(result) or any(
        character.isspace() for character in result
    ):
        raise TextValidationError(
            "Email", "must not contain whitespace or control characters."
        )
    local, separator, domain = result.rpartition("@")
    if not separator or len(local) > 64:
        raise TextValidationError("Email", "must be a valid email address.")
    if (
        local.startswith(".")
        or local.endswith(".")
        or ".." in local
        or not _EMAIL_LOCAL.fullmatch(local)
    ):
        raise TextValidationError("Email", "must be a valid email address.")
    labels = domain.split(".")
    if len(labels) < 2 or any(
        not _EMAIL_LABEL.fullmatch(label) for label in labels
    ):
        raise TextValidationError("Email", "must be a valid email address.")
    if not _EMAIL_TLD.fullmatch(labels[-1]):
        raise TextValidationError(
            "Email", "must contain a valid top-level domain."
        )
    return result


def validate_admin_username(value: str) -> str:
    return TextValidator.validate_username(value, field_username="Username")
