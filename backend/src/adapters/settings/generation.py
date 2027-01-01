from adapters.settings import BaseAppSettings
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
from domain.constants.generation_images import MAX_GENERATION_IMAGE_BYTES
from domain.enums import GenerationProvider
from domain.policies.generation import (
    GenerationPolicy,
    GenerationProviderPolicy,
    GenerationRuntimePolicy,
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

    GENERATION_INPUT_TTL_SECONDS: int = DEFAULT_GENERATION_INPUT_TTL_SECONDS
    GENERATION_IMAGE_MAX_BYTES: int = MAX_GENERATION_IMAGE_BYTES
    GENERATION_RESULT_UPLOAD_BASE_URL: str = DEFAULT_GENERATION_RESULT_UPLOAD_BASE_URL
    GENERATION_RESULT_TOKEN_SECRET: str = ""
    GENERATION_RESULT_TOKEN_TTL_SECONDS: int = 7200
    GENERATION_RESULT_MAX_FILE_BYTES: int = DEFAULT_GENERATION_RESULT_MAX_FILE_BYTES
    GENERATION_RESULT_MAX_TOTAL_BYTES: int = DEFAULT_GENERATION_RESULT_MAX_TOTAL_BYTES
    GENERATION_MAX_INLINE_ASSET_BYTES: int = DEFAULT_GENERATION_MAX_INLINE_ASSET_BYTES

    CHARACTER_HUNYUAN_COST_CREDITS: int = DEFAULT_CHARACTER_HUNYUAN_COST_CREDITS
    ANIMATION_COST_CREDITS: int = DEFAULT_ANIMATION_COST_CREDITS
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
                    label=HUNYUAN_PROVIDER_LABEL,
                    description=HUNYUAN_PROVIDER_DESCRIPTION,
                    cost_credits=self.CHARACTER_HUNYUAN_COST_CREDITS,
                ),
            ),
            animation_cost_credits=self.ANIMATION_COST_CREDITS,
            duration_min_seconds=self.ANIMATION_DURATION_MIN_SECONDS,
            duration_max_seconds=self.ANIMATION_DURATION_MAX_SECONDS,
            duration_default_seconds=self.ANIMATION_DURATION_DEFAULT_SECONDS,
            max_prompt_length=self.MAX_PROMPT_LENGTH,
            max_clip_name_length=self.MAX_CLIP_NAME_LENGTH,
            idle_prompt=DEFAULT_IDLE_PROMPT,
            runpod_endpoint_id=self.RUNPOD_ENDPOINT_ID,
        )

    def runtime_policy(self) -> GenerationRuntimePolicy:
        return GenerationRuntimePolicy(
            input_ttl_seconds=self.GENERATION_INPUT_TTL_SECONDS,
            result_upload_base_url=self.GENERATION_RESULT_UPLOAD_BASE_URL,
            max_inline_asset_bytes=self.GENERATION_MAX_INLINE_ASSET_BYTES,
            max_result_file_bytes=self.GENERATION_RESULT_MAX_FILE_BYTES,
            max_result_total_bytes=self.GENERATION_RESULT_MAX_TOTAL_BYTES,
        )
