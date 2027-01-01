from typing import Final

from domain.enums import GenerationProvider, GenerationStatus

ACTIVE_GENERATION_STATUSES: Final[tuple[GenerationStatus, ...]] = (
    GenerationStatus.PENDING,
    GenerationStatus.QUEUED,
    GenerationStatus.PROCESSING,
)
PROVIDER_FAILURE_STATUSES: Final[dict[str, GenerationStatus]] = {
    "failed": GenerationStatus.FAILED,
    "cancelled": GenerationStatus.CANCELLED,
    "timed_out": GenerationStatus.TIMED_OUT,
}

GENERATION_IDEMPOTENCY_KEY_MAX_LENGTH: Final = 128
GENERATION_NAME_MAX_LENGTH: Final = 44

CLIP_NAME_PATTERN: Final = r"^[a-z0-9][a-z0-9_-]*$"
MAX_CLIP_NAME_LENGTH: Final = 100
DEFAULT_MAX_PROMPT_LENGTH: Final = 1024
DEFAULT_MAX_CLIP_NAME_LENGTH: Final = 40
DEFAULT_MIN_DURATION_SECONDS: Final = 2
DEFAULT_MAX_DURATION_SECONDS: Final = 10
DEFAULT_DURATION_SECONDS: Final = 3

CHARACTER_PROVIDER_VALUES: Final = (GenerationProvider.HUNYUAN.value,)
ANIMATION_PROVIDER_VALUE: Final = GenerationProvider.HYMOTION.value
ALL_PROVIDER_VALUES: Final = tuple(provider.value for provider in GenerationProvider)

DEFAULT_CHARACTER_HUNYUAN_COST_CREDITS: Final = 40
DEFAULT_ANIMATION_COST_CREDITS: Final = 25
HUNYUAN_PROVIDER_LABEL: Final = "Hunyuan 2.1"
HUNYUAN_PROVIDER_DESCRIPTION: Final = "Local studio model — balanced quality and cost."
DEFAULT_IDLE_PROMPT: Final = (
    "A person stands idle, breathing gently, small relaxed movements."
)

DEFAULT_GENERATION_INPUT_TTL_SECONDS: Final = 1800
DEFAULT_GENERATION_RESULT_UPLOAD_BASE_URL: Final = "http://localhost:8000"
DEFAULT_GENERATION_MAX_INLINE_ASSET_BYTES: Final = 25 * 1024 * 1024
DEFAULT_GENERATION_RESULT_MAX_FILE_BYTES: Final = 50 * 1024 * 1024
DEFAULT_GENERATION_RESULT_MAX_TOTAL_BYTES: Final = 100 * 1024 * 1024
