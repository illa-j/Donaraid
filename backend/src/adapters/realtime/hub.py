import asyncio
import contextlib
import logging
from collections.abc import Awaitable
from typing import Any, cast
from uuid import UUID

from redis.asyncio import Redis

from adapters.realtime.overlay_notifier import (
    OVERLAY_NOTIFICATION_CHANNEL_PREFIX,
    OVERLAY_NOTIFICATION_CHANNEL_SUFFIX,
)

logger = logging.getLogger(__name__)


class OverlayRealtimeHub:
    """Process-local fan-out of Redis overlay action wake-up notifications."""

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
        self._waiters: dict[UUID, set[asyncio.Event]] = {}
        self._task: asyncio.Task[None] | None = None

    async def start(self) -> None:
        if self._task is None or self._task.done():
            self._task = asyncio.create_task(self._listen())

    async def stop(self) -> None:
        task = self._task
        self._task = None
        if task is None:
            return
        task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await task

    def subscribe(self, overlay_id: UUID) -> asyncio.Event:
        event = asyncio.Event()
        self._waiters.setdefault(overlay_id, set()).add(event)
        return event

    def unsubscribe(self, overlay_id: UUID, event: asyncio.Event) -> None:
        waiters = self._waiters.get(overlay_id)
        if waiters is None:
            return
        waiters.discard(event)
        if not waiters:
            self._waiters.pop(overlay_id, None)

    def notify_local(self, overlay_id: UUID) -> None:
        for event in self._waiters.get(overlay_id, ()):
            event.set()

    async def _listen(self) -> None:
        pattern = f"{self._channel_prefix}*{self._channel_suffix}"
        while True:
            pubsub = self._redis.pubsub()
            try:
                await cast(Awaitable[Any], pubsub.psubscribe(pattern))
                while True:
                    message = await cast(
                        Awaitable[dict[str, Any] | None],
                        pubsub.get_message(
                            ignore_subscribe_messages=True,
                            timeout=1.0,
                        ),
                    )
                    if message is None:
                        continue
                    if message.get("type") != "pmessage":
                        continue
                    channel = message.get("channel")
                    if isinstance(channel, bytes):
                        channel = channel.decode()
                    if not isinstance(channel, str):
                        continue
                    overlay_id = self._parse_overlay_id(channel)
                    if overlay_id is not None:
                        self.notify_local(overlay_id)
            except asyncio.CancelledError:
                raise
            except Exception:
                logger.warning(
                    "Overlay realtime hub listener failed; retrying",
                    exc_info=True,
                )
                await asyncio.sleep(1)
            finally:
                with contextlib.suppress(Exception):
                    await cast(Awaitable[Any], pubsub.aclose())

    def _parse_overlay_id(self, channel: str) -> UUID | None:
        if not channel.startswith(self._channel_prefix):
            return None
        if not channel.endswith(self._channel_suffix):
            return None
        raw = channel[
            len(self._channel_prefix) : len(channel) - len(self._channel_suffix)
        ]
        try:
            return UUID(raw)
        except ValueError:
            return None
