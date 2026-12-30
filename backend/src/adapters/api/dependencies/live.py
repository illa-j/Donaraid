from functools import lru_cache
from uuid import UUID

from redis.asyncio import Redis

from adapters.database import DatabaseManager, session_scope
from adapters.database.repositories import (
    AnimationRepository,
    CharacterRepository,
    LiveChannelRepository,
    OverlayActionRepository,
    OverlayRepository,
)
from adapters.realtime import OverlayRealtimeHub, RedisOverlayActionNotifier
from adapters.settings import settings
from domain.entities import Animation, Character, Overlay, OverlayAction
from domain.services import OverlayActionService, OverlayService
from ports.services import (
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
def get_overlay_hub() -> OverlayRealtimeHub:
    return OverlayRealtimeHub(_overlay_redis())


class SessionOverlaySocketBackend(OverlaySocketBackendInterface):
    """Opens a short database session per WebSocket operation."""

    async def load_public(
        self, token: str
    ) -> tuple[Overlay, Character, list[Animation]]:
        async with session_scope() as session:
            db = DatabaseManager(session)
            service = OverlayService(
                OverlayRepository(db),
                CharacterRepository(db),
                AnimationRepository(db),
                LiveChannelRepository(db),
                db,
            )
            return await service.get_public(token)

    async def next_action(self, overlay_id: UUID) -> OverlayAction | None:
        async with session_scope() as session:
            db = DatabaseManager(session)
            service = OverlayActionService(OverlayActionRepository(db), db)
            return await service.next_action(overlay_id)

    async def acknowledge(self, overlay_id: UUID, action_id: UUID) -> bool:
        async with session_scope() as session:
            db = DatabaseManager(session)
            service = OverlayActionService(OverlayActionRepository(db), db)
            return await service.acknowledge(overlay_id, action_id)


def get_overlay_socket_backend() -> OverlaySocketBackendInterface:
    return SessionOverlaySocketBackend()


async def close_overlay_notifier() -> None:
    if get_overlay_hub.cache_info().currsize:
        await get_overlay_hub().stop()
        get_overlay_hub.cache_clear()
    if get_overlay_notifier.cache_info().currsize:
        get_overlay_notifier.cache_clear()
    if _overlay_redis.cache_info().currsize:
        await _overlay_redis().aclose()
        _overlay_redis.cache_clear()
