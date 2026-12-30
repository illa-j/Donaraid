from functools import lru_cache

from adapters.runpod import RunPodGenerationProvider
from adapters.tencent3d import TencentHy3D36Client
from ports.services import (
    CharacterModelProviderInterface,
    GenerationProviderInterface,
)


@lru_cache
def get_generation_provider() -> GenerationProviderInterface:
    return RunPodGenerationProvider()


@lru_cache
def get_character_model_provider() -> CharacterModelProviderInterface:
    return TencentHy3D36Client()


async def close_generation_providers() -> None:
    if get_generation_provider.cache_info().currsize:
        await get_generation_provider().aclose()
        get_generation_provider.cache_clear()
    if get_character_model_provider.cache_info().currsize:
        await get_character_model_provider().aclose()
        get_character_model_provider.cache_clear()
