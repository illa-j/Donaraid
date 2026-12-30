from adapters.settings.base import BaseAppSettings


class GoogleSettings(BaseAppSettings):
    GOOGLE_CLIENT_ID: str = ""
    GOOGLE_CLIENT_SECRET: str = ""
    GOOGLE_REDIRECT_URI: str = (
        "http://localhost:8000/api/v1/users/auth/google/callback"
    )
    GOOGLE_OAUTH_SCOPES: str = "openid email profile"
    GOOGLE_JWKS_URL: str = "https://www.googleapis.com/oauth2/v3/certs"
    GOOGLE_JWKS_TTL_MINUTES: int = 60
    GOOGLE_CLOCK_SKEW_SECONDS: int = 60


class TelegramSettings(BaseAppSettings):
    TELEGRAM_BOT_TOKEN: str = ""
    TELEGRAM_WEBHOOK_SECRET: str = ""
    TELEGRAM_OAUTH_REDIRECT_URI: str = (
        "http://localhost:8000/api/v1/users/auth/telegram/callback"
    )
    TELEGRAM_OAUTH_ORIGIN: str = "http://localhost:3000"
