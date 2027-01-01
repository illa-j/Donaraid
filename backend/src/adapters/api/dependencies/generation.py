from functools import lru_cache

from redis.asyncio import Redis

from adapters.images import PillowGenerationImageProcessor
from adapters.queue import ArqGenerationDispatchQueue
from adapters.redis import RedisGenerationInputBuffer
from adapters.security import build_result_upload_signer
from adapters.settings import settings
from ports.services import (
    GenerationDispatchQueueInterface,
    GenerationImageProcessorInterface,
    GenerationInputBufferInterface,
    GenerationResultSignerInterface,
)


@lru_cache
def _generation_redis() -> Redis:
    return Redis.from_url(
        settings.REDIS_SETTINGS.REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=2.0,
        socket_timeout=2.0,
    )


@lru_cache
def get_generation_input_buffer() -> GenerationInputBufferInterface:
    return RedisGenerationInputBuffer(_generation_redis())


@lru_cache
def get_generation_image_processor() -> GenerationImageProcessorInterface:
    return PillowGenerationImageProcessor(
        max_bytes=settings.GENERATION_SETTINGS.GENERATION_IMAGE_MAX_BYTES
    )


@lru_cache
def get_generation_result_signer() -> GenerationResultSignerInterface:
    return build_result_upload_signer()


@lru_cache
def get_generation_dispatch_queue() -> GenerationDispatchQueueInterface:
    return ArqGenerationDispatchQueue(settings.REDIS_SETTINGS.REDIS_URL)


async def close_generation_dependencies() -> None:
    if get_generation_dispatch_queue.cache_info().currsize:
        await get_generation_dispatch_queue().aclose()
        get_generation_dispatch_queue.cache_clear()
    get_generation_result_signer.cache_clear()
    get_generation_image_processor.cache_clear()
    get_generation_input_buffer.cache_clear()
    if _generation_redis.cache_info().currsize:
        await _generation_redis().aclose()
        _generation_redis.cache_clear()


def get_generation_image_max_bytes() -> int:
    return settings.GENERATION_SETTINGS.GENERATION_IMAGE_MAX_BYTES


def get_generation_result_limits() -> tuple[int, int]:
    generation_settings = settings.GENERATION_SETTINGS
    return (
        generation_settings.GENERATION_RESULT_MAX_FILE_BYTES,
        generation_settings.GENERATION_RESULT_MAX_TOTAL_BYTES,
    )
