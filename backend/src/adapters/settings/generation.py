from adapters.settings import BaseAppSettings
from domain.enums import GenerationProvider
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
    RUNPOD_POLL_INTERVAL_SECONDS: int = 2
    GENERATION_STALE_SECONDS: int = 1800

    CHARACTER_HUNYUAN_COST_CREDITS: int = 40
    CHARACTER_HY3D36_COST_CREDITS: int = 600
    ANIMATION_COST_CREDITS: int = 25
    ANIMATION_DURATION_MIN_SECONDS: int = DEFAULT_MIN_DURATION_SECONDS
    ANIMATION_DURATION_MAX_SECONDS: int = DEFAULT_MAX_DURATION_SECONDS
    ANIMATION_DURATION_DEFAULT_SECONDS: int = DEFAULT_DURATION_SECONDS
    MAX_PROMPT_LENGTH: int = DEFAULT_MAX_PROMPT_LENGTH
    MAX_CLIP_NAME_LENGTH: int = DEFAULT_MAX_CLIP_NAME_LENGTH

    HY3D_API_URL: str = ""
    HY3D_API_KEY: str = ""
    HY3D_TIMEOUT_SECONDS: int = 300

    def policy(self) -> GenerationPolicy:
        return GenerationPolicy(
            providers=(
                GenerationProviderPolicy(
                    id=GenerationProvider.HUNYUAN,
                    label="Hunyuan 2.1",
                    description="Local studio model — balanced quality and cost.",
                    cost_credits=self.CHARACTER_HUNYUAN_COST_CREDITS,
                ),
                GenerationProviderPolicy(
                    id=GenerationProvider.HY3D36,
                    label="Hy3D 3.6",
                    description="Tencent API — higher detail for complex references.",
                    cost_credits=self.CHARACTER_HY3D36_COST_CREDITS,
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
