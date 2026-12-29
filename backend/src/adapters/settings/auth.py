from adapters.settings.base import BaseAppSettings


class GoogleSettings(BaseAppSettings):
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_JWKS_URL: str = "https://www.googleapis.com/oauth2/v3/certs"
    GOOGLE_JWKS_TTL_MINUTES: int = 60
    GOOGLE_CLOCK_SKEW_SECONDS: int = 60


class TelegramSettings(BaseAppSettings):
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_WEBHOOK_SECRET: str = ""
