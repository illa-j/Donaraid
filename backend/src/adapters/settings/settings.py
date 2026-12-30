from pydantic import Field

from adapters.settings.auth import GoogleSettings, TelegramSettings
from adapters.settings.base import BaseAppSettings
from adapters.settings.cookies import CookieSettings
from adapters.settings.database import DatabaseSettings
from adapters.settings.stars import StarsSettings
from adapters.settings.tokens import JwtTokenSettings


class Settings(BaseAppSettings):
    DATABASE_SETTINGS: DatabaseSettings = Field(default_factory=DatabaseSettings)
    JWT_TOKEN_SETTINGS: JwtTokenSettings = Field(default_factory=JwtTokenSettings)
    COOKIE_SETTINGS: CookieSettings = Field(default_factory=CookieSettings)
    GOOGLE_SETTINGS: GoogleSettings = Field(default_factory=GoogleSettings)
    TELEGRAM_SETTINGS: TelegramSettings = Field(default_factory=TelegramSettings)
    STARS_SETTINGS: StarsSettings = Field(default_factory=StarsSettings)


settings = Settings()
