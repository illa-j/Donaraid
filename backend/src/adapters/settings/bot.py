from adapters.settings import BaseAppSettings


class TelegramBotSettings(BaseAppSettings):
    TELEGRAM_BOT_CREDIT_PACKAGES: str = "100,500,1000,5000"
    TELEGRAM_BOT_THROTTLE_SECONDS: float = 0.5
    TELEGRAM_BOT_POLLING_LOCK_TTL_SECONDS: int = 30
    TELEGRAM_BOT_POLLING_LOCK_RETRY_SECONDS: float = 5.0

    @property
    def credit_packages(self) -> list[int]:
        packages: list[int] = []
        for part in self.TELEGRAM_BOT_CREDIT_PACKAGES.split(","):
            value = part.strip()
            if value.isdigit() and int(value) > 0:
                packages.append(int(value))
        return packages
