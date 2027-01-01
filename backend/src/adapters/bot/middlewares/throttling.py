import logging
from collections.abc import Awaitable, Callable
from time import monotonic
from typing import Any

from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message, TelegramObject
from aiogram.types import User as TelegramUser
from redis.asyncio import Redis

Handler = Callable[[TelegramObject, dict[str, Any]], Awaitable[Any]]
logger = logging.getLogger(__name__)


class ThrottlingMiddleware(BaseMiddleware):
    def __init__(
        self,
        interval_seconds: float,
        *,
        redis_client: Redis | None = None,
        redis_prefix: str = "donaraid:bot:throttle:",
    ) -> None:
        self._interval_seconds = interval_seconds
        self._redis = redis_client
        self._redis_prefix = redis_prefix
        self._last_action_at: dict[int, float] = {}
        self._last_prune_at = 0.0

    async def _is_allowed(self, user_id: int) -> bool:
        if self._redis is not None:
            ttl_ms = max(1, int(self._interval_seconds * 1000))
            try:
                result = await self._redis.set(
                    f"{self._redis_prefix}{user_id}",
                    "1",
                    nx=True,
                    px=ttl_ms,
                )
            except Exception:
                logger.warning(
                    "Redis bot throttling failed for user %s", user_id, exc_info=True
                )
                return True
            return bool(result)
        now = monotonic()
        if now - self._last_prune_at >= 60.0:
            cutoff = now - self._interval_seconds
            self._last_action_at = {
                uid: timestamp
                for uid, timestamp in self._last_action_at.items()
                if timestamp > cutoff
            }
            self._last_prune_at = now
        previous = self._last_action_at.get(user_id)
        if previous is not None and now - previous < self._interval_seconds:
            return False
        self._last_action_at[user_id] = now
        return True

    async def __call__(
        self,
        handler: Handler,
        event: TelegramObject,
        data: dict[str, Any],
    ) -> Any:
        if self._interval_seconds <= 0:
            return await handler(event, data)
        if isinstance(event, Message) and event.successful_payment is not None:
            return await handler(event, data)

        tg_user = data.get("event_from_user")
        if not isinstance(tg_user, TelegramUser) or tg_user.is_bot:
            return await handler(event, data)

        if not await self._is_allowed(tg_user.id):
            if isinstance(event, CallbackQuery):
                await event.answer("Зачекайте секунду…")
            return None
        return await handler(event, data)
