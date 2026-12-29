from pydantic import Field

from adapters.settings.base import BaseAppSettings
from adapters.settings.database import DatabaseSettings


class Settings(BaseAppSettings):
    DATABASE_SETTINGS: DatabaseSettings = Field(default_factory=DatabaseSettings)


settings = Settings()
