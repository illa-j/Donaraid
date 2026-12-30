from adapters.settings import BaseAppSettings


class RedisSettings(BaseAppSettings):
    REDIS_URL: str = "redis://localhost:6379/0"
