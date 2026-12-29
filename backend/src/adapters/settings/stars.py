from decimal import Decimal

from pydantic import Field

from adapters.settings.base import BaseAppSettings


class StarsSettings(BaseAppSettings):
    STARS_PER_CREDIT: Decimal = Field(default=Decimal("1"), gt=0)
    MIN_CREDITS: int = Field(default=1, ge=1)
    MAX_CREDITS: int = Field(default=10_000, ge=1)
