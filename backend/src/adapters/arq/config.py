from arq.connections import RedisSettings

from adapters.settings import settings


def build_redis_settings(redis_url: str | None = None) -> RedisSettings:
    return RedisSettings.from_dsn(redis_url or settings.REDIS_SETTINGS.REDIS_URL)
