from datetime import datetime
from uuid import UUID

from pydantic import Field

from adapters.api.schemas.common.base import ApiSchema
from adapters.api.schemas.common.fields import (
    INT32_MAX,
    PositiveInt,
    UrlField,
)
from adapters.settings import settings
from domain.enums import PaymentStatus


class StarsInvoiceCreateSchema(ApiSchema):
    credits: int = Field(
        ge=settings.STARS_SETTINGS.MIN_CREDITS,
        le=min(settings.STARS_SETTINGS.MAX_CREDITS, INT32_MAX),
        strict=True,
    )


class StarsInvoiceSchema(ApiSchema):
    payment_id: UUID
    invoice_link: UrlField
    stars: PositiveInt
    credits: PositiveInt


class PaymentSchema(ApiSchema):
    id: UUID
    user_id: UUID
    credits: int = Field(gt=0)
    stars_amount: int = Field(gt=0)
    payload: str = Field(min_length=1, max_length=255)
    status: PaymentStatus
    telegram_payment_charge_id: str | None = None
    provider_payment_charge_id: str | None = None
    payment_link: str | None = None
    payer_telegram_id: int | None = None
    telegram_bot_id: int | None = None
    completed_at: datetime | None = None
    refunded_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
