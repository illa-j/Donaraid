from dataclasses import dataclass

from domain.constants.generation import (
    DEFAULT_ANIMATION_COST_CREDITS,
    DEFAULT_CHARACTER_HUNYUAN_COST_CREDITS,
    DEFAULT_DURATION_SECONDS,
    DEFAULT_GENERATION_INPUT_TTL_SECONDS,
    DEFAULT_GENERATION_MAX_INLINE_ASSET_BYTES,
    DEFAULT_GENERATION_RESULT_MAX_FILE_BYTES,
    DEFAULT_GENERATION_RESULT_MAX_TOTAL_BYTES,
    DEFAULT_GENERATION_RESULT_UPLOAD_BASE_URL,
    DEFAULT_IDLE_PROMPT,
    DEFAULT_MAX_CLIP_NAME_LENGTH,
    DEFAULT_MAX_DURATION_SECONDS,
    DEFAULT_MAX_PROMPT_LENGTH,
    DEFAULT_MIN_DURATION_SECONDS,
    HUNYUAN_PROVIDER_DESCRIPTION,
    HUNYUAN_PROVIDER_LABEL,
)
from domain.enums import GenerationProvider


@dataclass(frozen=True)
class GenerationProviderPolicy:
    id: GenerationProvider
    label: str
    description: str
    cost_credits: int


@dataclass(frozen=True)
class GenerationPolicy:
    providers: tuple[GenerationProviderPolicy, ...]
    animation_cost_credits: int
    duration_min_seconds: int
    duration_max_seconds: int
    duration_default_seconds: int
    max_prompt_length: int
    max_clip_name_length: int
    idle_prompt: str
    runpod_endpoint_id: str = ""

    def character_cost(self, provider: str) -> int:
        for item in self.providers:
            if item.id.value == provider:
                return item.cost_credits
        raise KeyError(provider)

    def options(self) -> dict[str, object]:
        return {
            "character_providers": [
                {
                    "id": item.id.value,
                    "label": item.label,
                    "description": item.description,
                    "cost_credits": item.cost_credits,
                }
                for item in self.providers
            ],
            "animation_cost_credits": self.animation_cost_credits,
            "animation_duration_seconds": {
                "min": self.duration_min_seconds,
                "max": self.duration_max_seconds,
                "default": self.duration_default_seconds,
            },
            "max_prompt_length": self.max_prompt_length,
            "max_clip_name_length": self.max_clip_name_length,
        }


@dataclass(frozen=True)
class GenerationRuntimePolicy:
    input_ttl_seconds: int = DEFAULT_GENERATION_INPUT_TTL_SECONDS
    result_upload_base_url: str = DEFAULT_GENERATION_RESULT_UPLOAD_BASE_URL
    max_inline_asset_bytes: int = DEFAULT_GENERATION_MAX_INLINE_ASSET_BYTES
    max_result_file_bytes: int = DEFAULT_GENERATION_RESULT_MAX_FILE_BYTES
    max_result_total_bytes: int = DEFAULT_GENERATION_RESULT_MAX_TOTAL_BYTES


DEFAULT_GENERATION_POLICY = GenerationPolicy(
    providers=(
        GenerationProviderPolicy(
            id=GenerationProvider.HUNYUAN,
            label=HUNYUAN_PROVIDER_LABEL,
            description=HUNYUAN_PROVIDER_DESCRIPTION,
            cost_credits=DEFAULT_CHARACTER_HUNYUAN_COST_CREDITS,
        ),
    ),
    animation_cost_credits=DEFAULT_ANIMATION_COST_CREDITS,
    duration_min_seconds=DEFAULT_MIN_DURATION_SECONDS,
    duration_max_seconds=DEFAULT_MAX_DURATION_SECONDS,
    duration_default_seconds=DEFAULT_DURATION_SECONDS,
    max_prompt_length=DEFAULT_MAX_PROMPT_LENGTH,
    max_clip_name_length=DEFAULT_MAX_CLIP_NAME_LENGTH,
    idle_prompt=DEFAULT_IDLE_PROMPT,
)
