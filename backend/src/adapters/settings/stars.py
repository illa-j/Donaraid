from decimal import Decimal

from pydantic import Field

from adapters.settings import BaseAppSettings


class StarsSettings(BaseAppSettings):
    STARS_PER_CREDIT: Decimal = Field(default=Decimal("1"), gt=0)
    MIN_CREDITS: int = Field(default=1, ge=1)
    MAX_CREDITS: int = Field(default=10_000, ge=1)
    PENDING_INVOICE_TTL_SECONDS: int = Field(default=300, ge=30)
