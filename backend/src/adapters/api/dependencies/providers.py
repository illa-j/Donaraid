from functools import lru_cache

from adapters.runpod import RunPodGenerationProvider
from ports.services import GenerationProviderInterface


@lru_cache
def get_generation_provider() -> GenerationProviderInterface:
    return RunPodGenerationProvider()


async def close_generation_providers() -> None:
    if get_generation_provider.cache_info().currsize:
        await get_generation_provider().aclose()
        get_generation_provider.cache_clear()
