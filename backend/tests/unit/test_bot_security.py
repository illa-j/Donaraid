from typing import Any, cast
from unittest.mock import AsyncMock

import pytest
from aiogram.types import TelegramObject
from redis.asyncio import Redis

import adapters.bot.polling as polling_module
from adapters.bot.middlewares import ThrottlingMiddleware
from adapters.bot.runtime import PollingLeaderLock, PollingLeaderLostError
from adapters.settings import settings
from tests.support import message_update, successful_payment_update


class FakeRedis:
    def __init__(self) -> None:
        self.calls: list[tuple[Any, ...]] = []
        self.set_result: bool = True
        self.eval_result: int = 1
        self.set_error: Exception | None = None

    async def set(self, *args: Any, **kwargs: Any) -> bool:
        self.calls.append(("set", args, kwargs))
        if self.set_error is not None:
            raise self.set_error
        return self.set_result

    async def eval(self, *args: Any) -> int:
        self.calls.append(("eval", args))
        return self.eval_result


async def test_polling_leader_lock_acquire_renew_release() -> None:
    redis_client = FakeRedis()
    lock = PollingLeaderLock(
        cast(Redis, redis_client),
        key="lock-key",
        owner="owner-1",
        ttl_seconds=30,
    )
    assert await lock.acquire() is True
    assert redis_client.calls[-1] == (
        "set",
        ("lock-key", "owner-1"),
        {"nx": True, "ex": 30},
    )

    redis_client.set_result = False
    assert await lock.acquire() is False

    assert await lock.renew() is True
    assert redis_client.calls[-1][0] == "eval"
    assert redis_client.calls[-1][1][2:] == ("lock-key", "owner-1", "30")

    redis_client.eval_result = 0
    assert await lock.renew() is False
    await lock.release()
    assert redis_client.calls[-1][0] == "eval"


async def test_renew_lock_raises_when_lock_lost(monkeypatch) -> None:
    lock = AsyncMock(spec=PollingLeaderLock)
    lock.renew.return_value = False
    sleep_mock = AsyncMock()
    monkeypatch.setattr(polling_module.asyncio, "sleep", sleep_mock)
    with pytest.raises(PollingLeaderLostError):
        await polling_module._renew_lock(cast(PollingLeaderLock, lock), 30)
    sleep_mock.assert_awaited_once_with(10.0)


async def test_throttling_middleware_redis_allowed_denied_and_failure() -> None:
    calls: list[int] = []

    async def handler(event: TelegramObject, data: dict[str, Any]) -> str:
        calls.append(1)
        return "ok"

    redis_client = FakeRedis()
    redis_client.set_result = True
    middleware = ThrottlingMiddleware(
        10,
        redis_client=cast(Redis, redis_client),
    )
    bot_update = message_update(
        AsyncMock(),
        7777,
        "/start",
    )
    message = bot_update.message
    assert message is not None
    user = message.from_user
    assert user is not None
    data = {"event_from_user": user}

    redis_client.set_result = True
    assert await middleware(handler, message, data) == "ok"
    redis_client.set_result = False
    assert await middleware(handler, message, data) is None
    assert len(calls) == 1

    redis_client.set_error = RuntimeError("redis down")
    assert await middleware(handler, message, data) == "ok"
    assert len(calls) == 2


async def test_throttling_middleware_skips_successful_payment() -> None:
    calls: list[int] = []

    async def handler(event: TelegramObject, data: dict[str, Any]) -> str:
        calls.append(1)
        return "ok"

    redis_client = FakeRedis()
    redis_client.set_result = False
    middleware = ThrottlingMiddleware(
        10,
        redis_client=cast(Redis, redis_client),
    )
    bot = AsyncMock()
    update = successful_payment_update(bot, 7777, "payload")
    message = update.message
    assert message is not None
    data = {"event_from_user": message.from_user}
    assert await middleware(handler, message, data) == "ok"
    assert len(calls) == 1
    assert redis_client.calls == []


def test_bot_token_is_secret() -> None:
    telegram = settings.TELEGRAM_SETTINGS
    assert "123456:test-telegram-bot-token" not in repr(telegram)
    assert (
        telegram.TELEGRAM_BOT_TOKEN.get_secret_value()
        == "123456:test-telegram-bot-token"
    )
