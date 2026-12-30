from collections.abc import Awaitable
from typing import Any, cast
from uuid import UUID

from redis.asyncio import Redis

from ports.services import OverlayActionNotifierInterface

OVERLAY_NOTIFICATION_CHANNEL_PREFIX = "donaraid:overlay:"
OVERLAY_NOTIFICATION_CHANNEL_SUFFIX = ":actions"


def overlay_notification_channel(overlay_id: UUID) -> str:
    return (
        f"{OVERLAY_NOTIFICATION_CHANNEL_PREFIX}{overlay_id}"
        f"{OVERLAY_NOTIFICATION_CHANNEL_SUFFIX}"
    )


class RedisOverlayActionNotifier(OverlayActionNotifierInterface):
    def __init__(
        self,
        redis: Redis,
        *,
        channel_prefix: str = OVERLAY_NOTIFICATION_CHANNEL_PREFIX,
        channel_suffix: str = OVERLAY_NOTIFICATION_CHANNEL_SUFFIX,
    ) -> None:
        self._redis = redis
        self._channel_prefix = channel_prefix
        self._channel_suffix = channel_suffix

    async def notify(self, overlay_id: UUID) -> None:
        channel = f"{self._channel_prefix}{overlay_id}{self._channel_suffix}"
        await cast(Awaitable[Any], self._redis.publish(channel, "1"))
