from pydantic import Field

from adapters.settings import BaseAppSettings


class TelegramBotSettings(BaseAppSettings):
    TELEGRAM_BOT_CREDIT_PACKAGES: str = "100,500,1000,5000"
    TELEGRAM_BOT_THROTTLE_SECONDS: float = 0.5
    TELEGRAM_BOT_POLLING_LOCK_TTL_SECONDS: int = 30
    TELEGRAM_BOT_POLLING_LOCK_RETRY_SECONDS: float = 5.0
    TELEGRAM_BOT_PAYMENT_RETRY_ATTEMPTS: int = Field(default=3, ge=1, le=10)
    TELEGRAM_BOT_PAYMENT_RETRY_BASE_DELAY_SECONDS: float = Field(
        default=0.5, ge=0, le=30
    )

    @property
    def credit_packages(self) -> list[int]:
        packages: list[int] = []
        for part in self.TELEGRAM_BOT_CREDIT_PACKAGES.split(","):
            value = part.strip()
            if value.isdigit() and int(value) > 0:
                packages.append(int(value))
        return packages
