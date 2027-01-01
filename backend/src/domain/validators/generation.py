import re

from domain.constants.generation import (
    ANIMATION_PROVIDER_VALUE,
    CHARACTER_PROVIDER_VALUES,
    CLIP_NAME_PATTERN,
    GENERATION_IDEMPOTENCY_KEY_MAX_LENGTH,
    GENERATION_NAME_MAX_LENGTH,
    MAX_CLIP_NAME_LENGTH,
)
from domain.constants.generation_images import (
    ALLOWED_GENERATION_IMAGE_CONTENT_TYPES,
)
from domain.entities.generation import GenerationDraft, GenerationImageInput
from domain.exceptions import TextValidationError, ValidationError
from domain.policies.generation import GenerationPolicy
from domain.validators import TextValidator

_CLIP_NAME_REGEX = re.compile(CLIP_NAME_PATTERN)


def validate_prompt(prompt: str | None, *, max_length: int) -> str:
    cleaned = (prompt or "").strip()
    if not cleaned:
        raise ValidationError("prompt", "Prompt is required")
    if len(cleaned) > max_length:
        raise ValidationError(
            "prompt",
            f"Prompt must be {max_length} characters or fewer",
        )
    return cleaned


def validate_idempotency_key(
    value: str | None,
    *,
    max_length: int = GENERATION_IDEMPOTENCY_KEY_MAX_LENGTH,
) -> str | None:
    if value is None:
        return None
    cleaned = value.strip()
    if not cleaned:
        return None
    if len(cleaned) > max_length:
        raise ValidationError(
            "idempotency_key",
            f"Idempotency key must be {max_length} characters or fewer",
        )
    return cleaned


def validate_character_options(draft: GenerationDraft) -> GenerationImageInput:
    if draft.provider not in CHARACTER_PROVIDER_VALUES:
        raise ValidationError("provider", "Choose a supported character provider")
    if (
        draft.character_id is not None
        or draft.duration_seconds is not None
        or draft.clip_name is not None
        or draft.is_loop is not None
    ):
        raise ValidationError(
            "type", "Character generation does not accept animation options"
        )
    if draft.input_image is None:
        raise ValidationError("input_image", "Reference image is required")
    image = draft.input_image
    if (
        not image.image_base64
        or image.image_mime not in ALLOWED_GENERATION_IMAGE_CONTENT_TYPES
        or not image.image_sha256
        or image.size_bytes <= 0
    ):
        raise ValidationError("input_image", "Generation input is empty")
    if draft.input_image_url is not None:
        raise ValidationError(
            "input_image_url",
            "Character generation accepts an uploaded image directly",
        )
    return image


def validate_animation_options(
    draft: GenerationDraft, policy: GenerationPolicy
) -> tuple[int, str]:
    if draft.provider not in (None, ANIMATION_PROVIDER_VALUE):
        raise ValidationError("provider", "Unsupported animation provider")
    if draft.character_id is None:
        raise ValidationError("character_id", "Choose a character")
    duration = draft.duration_seconds
    if duration is None or not (
        policy.duration_min_seconds <= duration <= policy.duration_max_seconds
    ):
        raise ValidationError(
            "duration_seconds",
            f"Duration must be between {policy.duration_min_seconds} "
            f"and {policy.duration_max_seconds} seconds",
        )
    clip_name = (draft.clip_name or "").strip()
    if (
        not clip_name
        or len(clip_name) > policy.max_clip_name_length
        or not _CLIP_NAME_REGEX.fullmatch(clip_name)
    ):
        raise ValidationError("clip_name", "Clip name must be a lowercase slug")
    return duration, clip_name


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
    if cleaned is None or not _CLIP_NAME_REGEX.fullmatch(cleaned):
        raise TextValidationError(
            "Clip name",
            "must be a lowercase slug (letters, digits, hyphen or underscore).",
        )
    return cleaned


def name_from_prompt(
    prompt: str | None,
    fallback: str,
    limit: int = GENERATION_NAME_MAX_LENGTH,
) -> str:
    raw = (prompt or "").strip()
    first = re.split(r"[.!?\n]", raw, maxsplit=1)[0].strip()
    base = first or fallback
    if len(base) <= limit:
        return base
    return f"{base[: limit - 1].rstrip()}…"
