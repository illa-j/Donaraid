from adapters.settings import BaseAppSettings
from domain.enums import GenerationProvider
from domain.generation_image_policy import MAX_GENERATION_IMAGE_BYTES
from domain.services.generation_policy import (
    GenerationPolicy,
    GenerationProviderPolicy,
)
from domain.validators.generation import (
    DEFAULT_DURATION_SECONDS,
    DEFAULT_MAX_CLIP_NAME_LENGTH,
    DEFAULT_MAX_DURATION_SECONDS,
    DEFAULT_MAX_PROMPT_LENGTH,
    DEFAULT_MIN_DURATION_SECONDS,
)


class GenerationSettings(BaseAppSettings):
    RUNPOD_API_KEY: str = ""
    RUNPOD_ENDPOINT_ID: str = ""
    RUNPOD_API_BASE: str = "https://api.runpod.ai/v2"
    RUNPOD_WEBHOOK_SECRET: str = ""
    RUNPOD_TIMEOUT_SECONDS: int = 900
    RUNPOD_SUBMIT_TIMEOUT_SECONDS: int = 30
    RUNPOD_POLL_INTERVAL_SECONDS: int = 2
    GENERATION_STALE_SECONDS: int = 1800

    GENERATION_INPUT_TTL_SECONDS: int = 1800
    GENERATION_IMAGE_MAX_BYTES: int = MAX_GENERATION_IMAGE_BYTES
    GENERATION_RESULT_UPLOAD_BASE_URL: str = "http://localhost:8000"
    GENERATION_RESULT_TOKEN_SECRET: str = ""
    GENERATION_RESULT_TOKEN_TTL_SECONDS: int = 7200
    GENERATION_RESULT_MAX_FILE_BYTES: int = 50 * 1024 * 1024
    GENERATION_RESULT_MAX_TOTAL_BYTES: int = 100 * 1024 * 1024
    GENERATION_MAX_INLINE_ASSET_BYTES: int = 25 * 1024 * 1024

    CHARACTER_HUNYUAN_COST_CREDITS: int = 40
    ANIMATION_COST_CREDITS: int = 25
    ANIMATION_DURATION_MIN_SECONDS: int = DEFAULT_MIN_DURATION_SECONDS
    ANIMATION_DURATION_MAX_SECONDS: int = DEFAULT_MAX_DURATION_SECONDS
    ANIMATION_DURATION_DEFAULT_SECONDS: int = DEFAULT_DURATION_SECONDS
    MAX_PROMPT_LENGTH: int = DEFAULT_MAX_PROMPT_LENGTH
    MAX_CLIP_NAME_LENGTH: int = DEFAULT_MAX_CLIP_NAME_LENGTH

    def policy(self) -> GenerationPolicy:
        return GenerationPolicy(
            providers=(
                GenerationProviderPolicy(
                    id=GenerationProvider.HUNYUAN,
                    label="Hunyuan 2.1",
                    description="Local studio model — balanced quality and cost.",
                    cost_credits=self.CHARACTER_HUNYUAN_COST_CREDITS,
                ),
            ),
            animation_cost_credits=self.ANIMATION_COST_CREDITS,
            duration_min_seconds=self.ANIMATION_DURATION_MIN_SECONDS,
            duration_max_seconds=self.ANIMATION_DURATION_MAX_SECONDS,
            duration_default_seconds=self.ANIMATION_DURATION_DEFAULT_SECONDS,
            max_prompt_length=self.MAX_PROMPT_LENGTH,
            max_clip_name_length=self.MAX_CLIP_NAME_LENGTH,
            idle_prompt=(
                "A person stands idle, breathing gently, small relaxed movements."
            ),
            runpod_endpoint_id=self.RUNPOD_ENDPOINT_ID,
        )
