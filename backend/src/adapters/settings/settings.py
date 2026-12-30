from pydantic import Field

from adapters.settings import (
    BaseAppSettings,
    CookieSettings,
    DatabaseSettings,
    GoogleSettings,
    JwtTokenSettings,
    RedisSettings,
    SecuritySettings,
    StarsSettings,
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
    SECURITY_SETTINGS: SecuritySettings = Field(default_factory=SecuritySettings)
    STARS_SETTINGS: StarsSettings = Field(default_factory=StarsSettings)


settings = Settings()
