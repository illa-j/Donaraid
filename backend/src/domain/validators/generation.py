import re
from typing import Final

from domain.enums import GenerationProvider
from domain.exceptions import TextValidationError
from domain.validators import TextValidator

CLIP_NAME_PATTERN: Final = r"^[a-z0-9][a-z0-9_-]*$"
CLIP_NAME_REGEX: Final = re.compile(CLIP_NAME_PATTERN)
MAX_CLIP_NAME_LENGTH: Final = 100
DEFAULT_MAX_PROMPT_LENGTH: Final = 1024
DEFAULT_MAX_CLIP_NAME_LENGTH: Final = 40
DEFAULT_MIN_DURATION_SECONDS: Final = 2
DEFAULT_MAX_DURATION_SECONDS: Final = 10
DEFAULT_DURATION_SECONDS: Final = 3

CHARACTER_PROVIDER_VALUES: Final = (
    GenerationProvider.HUNYUAN.value,
    GenerationProvider.HY3D36.value,
)
ANIMATION_PROVIDER_VALUE: Final = GenerationProvider.HYMOTION.value
ALL_PROVIDER_VALUES: Final = tuple(provider.value for provider in GenerationProvider)


def validate_clip_name(
    value: str | None,
    *,
    max_length: int = MAX_CLIP_NAME_LENGTH,
    column: str = "clip_name",
) -> str | None:
    if value is None:
        return None
    cleaned = TextValidator.validate_text(
        column, value, min_length=1, max_length=max_length, allow_none=True
    )
    if cleaned is None or not CLIP_NAME_REGEX.fullmatch(cleaned):
        raise TextValidationError(
            "Clip name",
            "must be a lowercase slug (letters, digits, hyphen or underscore).",
        )
    return cleaned
