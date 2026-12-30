from dataclasses import dataclass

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


DEFAULT_GENERATION_POLICY = GenerationPolicy(
    providers=(
        GenerationProviderPolicy(
            id=GenerationProvider.HUNYUAN,
            label="Hunyuan 2.1",
            description="Local studio model — balanced quality and cost.",
            cost_credits=40,
        ),
        GenerationProviderPolicy(
            id=GenerationProvider.HY3D36,
            label="Hy3D 3.6",
            description="Tencent API — higher detail for complex references.",
            cost_credits=600,
        ),
    ),
    animation_cost_credits=25,
    duration_min_seconds=2,
    duration_max_seconds=10,
    duration_default_seconds=3,
    max_prompt_length=1024,
    max_clip_name_length=40,
    idle_prompt="A person stands idle, breathing gently, small relaxed movements.",
)
