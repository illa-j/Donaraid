from functools import lru_cache

from redis.asyncio import Redis

from adapters.database import SessionOverlaySocketBackend
from adapters.redis import (
    OverlayRealtimeHub,
    RedisExtensionPairingStore,
    RedisOverlayActionNotifier,
)
from adapters.settings import settings
from ports.services import (
    ExtensionPairingStoreInterface,
    OverlayActionNotifierInterface,
    OverlaySocketBackendInterface,
)


@lru_cache
def _overlay_redis() -> Redis:
    return Redis.from_url(
        settings.REDIS_SETTINGS.REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=1.0,
        socket_timeout=1.0,
    )


@lru_cache
def get_overlay_notifier() -> OverlayActionNotifierInterface:
    return RedisOverlayActionNotifier(_overlay_redis())


@lru_cache
def get_extension_pairing_store() -> ExtensionPairingStoreInterface:
    return RedisExtensionPairingStore(_overlay_redis())


@lru_cache
def get_overlay_hub() -> OverlayRealtimeHub:
    return OverlayRealtimeHub(_overlay_redis())


def get_overlay_socket_backend() -> OverlaySocketBackendInterface:
    return SessionOverlaySocketBackend()


async def close_overlay_notifier() -> None:
    if get_overlay_hub.cache_info().currsize:
        await get_overlay_hub().stop()
        get_overlay_hub.cache_clear()
    if get_overlay_notifier.cache_info().currsize:
        get_overlay_notifier.cache_clear()
    if get_extension_pairing_store.cache_info().currsize:
        get_extension_pairing_store.cache_clear()
    if _overlay_redis.cache_info().currsize:
        await _overlay_redis().aclose()
        _overlay_redis.cache_clear()
