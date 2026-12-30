from pydantic import Field

from adapters.settings import (
    BaseAppSettings,
    CookieSettings,
    DatabaseSettings,
    GenerationSettings,
    GoogleSettings,
    JwtTokenSettings,
    MaintenanceSettings,
    RedisSettings,
    SecuritySettings,
    StarsSettings,
    StorageSettings,
    TelegramBotSettings,
    TelegramSettings,
)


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
