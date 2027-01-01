from pydantic import Field

from adapters.settings.auth import GoogleSettings, TelegramSettings
from adapters.settings.base import BaseAppSettings
from adapters.settings.bot import TelegramBotSettings
from adapters.settings.cookies import CookieSettings
from adapters.settings.database import DatabaseSettings
from adapters.settings.generation import GenerationSettings
from adapters.settings.maintenance import MaintenanceSettings
from adapters.settings.redis import RedisSettings
from adapters.settings.security import SecuritySettings
from adapters.settings.stars import StarsSettings
from adapters.settings.storage import StorageSettings
from adapters.settings.tokens import JwtTokenSettings


class Settings(BaseAppSettings):
    DATABASE_SETTINGS: DatabaseSettings = Field(
        default_factory=DatabaseSettings  # pyright: ignore[reportArgumentType]
    )
    JWT_TOKEN_SETTINGS: JwtTokenSettings = Field(
        default_factory=JwtTokenSettings  # pyright: ignore[reportArgumentType]
    )
    COOKIE_SETTINGS: CookieSettings = Field(default_factory=CookieSettings)
    GOOGLE_SETTINGS: GoogleSettings = Field(default_factory=GoogleSettings)
    TELEGRAM_SETTINGS: TelegramSettings = Field(default_factory=TelegramSettings)
    TELEGRAM_BOT_SETTINGS: TelegramBotSettings = Field(
        default_factory=TelegramBotSettings
    )
    REDIS_SETTINGS: RedisSettings = Field(default_factory=RedisSettings)
    MAINTENANCE_SETTINGS: MaintenanceSettings = Field(
        default_factory=MaintenanceSettings
    )
    SECURITY_SETTINGS: SecuritySettings = Field(default_factory=SecuritySettings)
    STARS_SETTINGS: StarsSettings = Field(default_factory=StarsSettings)
    STORAGE_SETTINGS: StorageSettings = Field(default_factory=StorageSettings)
    GENERATION_SETTINGS: GenerationSettings = Field(default_factory=GenerationSettings)


settings = Settings()
