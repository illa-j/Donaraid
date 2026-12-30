from collections.abc import Awaitable
from typing import Any, cast

from redis.asyncio import Redis

_RENEW_SCRIPT = """
if redis.call('get', KEYS[1]) == ARGV[1] then
    return redis.call('expire', KEYS[1], ARGV[2])
end
return 0
"""

_RELEASE_SCRIPT = """
if redis.call('get', KEYS[1]) == ARGV[1] then
    return redis.call('del', KEYS[1])
end
return 0
"""


class PollingLeaderLostError(RuntimeError):
    pass


class PollingLeaderLock:
    def __init__(
        self,
        redis_client: Redis,
        *,
        key: str,
        owner: str,
        ttl_seconds: int,
    ) -> None:
        self._redis = redis_client
        self._key = key
        self._owner = owner
        self._ttl_seconds = ttl_seconds

    async def acquire(self) -> bool:
        acquired = await self._redis.set(
            self._key,
            self._owner,
            nx=True,
            ex=self._ttl_seconds,
        )
        return bool(acquired)

    async def renew(self) -> bool:
        result = await cast(
            Awaitable[Any],
            self._redis.eval(
                _RENEW_SCRIPT,
                1,
                self._key,
                self._owner,
                str(self._ttl_seconds),
            ),
        )
        return bool(result)

    async def release(self) -> None:
        await cast(
            Awaitable[Any],
            self._redis.eval(
                _RELEASE_SCRIPT,
                1,
                self._key,
                self._owner,
            ),
        )
