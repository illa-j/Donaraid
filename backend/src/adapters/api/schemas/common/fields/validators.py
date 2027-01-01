from domain.validators import TextValidator


def validate_single_line(value: str) -> str:
    return TextValidator.validate_single_line(value) or ""


def validate_url_1024(value: str) -> str:
    return TextValidator.validate_url(value, max_length=1024) or ""


def validate_url_512(value: str) -> str:
    return TextValidator.validate_url(value, max_length=512) or ""


def validate_email(value: str) -> str:
    return TextValidator.validate_email(value) or ""


def validate_admin_username(value: str) -> str:
    return TextValidator.validate_username(value, field_username="Username")
