from datetime import datetime
from uuid import UUID

from pydantic import AwareDatetime, Field, model_validator

from adapters.api.schemas.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.fields import (
    INT32_MAX,
    PositiveBigInt,
    PositiveInt,
    Text255Field,
    UrlField,
)
from adapters.settings import settings
from domain.enums import PaymentStatus


def _validate_payment_state(
    *,
    status: PaymentStatus | None,
    completed_at: datetime | None,
    refunded_at: datetime | None,
    fields: set[str] | None,
) -> None:
    if completed_at is not None and refunded_at is not None:
        if refunded_at < completed_at:
            raise ValueError("refunded_at cannot be earlier than completed_at")
    if refunded_at is not None and status is not None:
        if status is not PaymentStatus.REFUNDED:
            raise ValueError(
                "refunded_at is only allowed for refunded payments"
            )

    if fields is None:
        if status is PaymentStatus.REFUNDED:
            if completed_at is None or refunded_at is None:
                raise ValueError(
                    "refunded payments require completed_at and refunded_at"
                )
        elif status is PaymentStatus.COMPLETED:
            if completed_at is None:
                raise ValueError(
                    "completed payments require completed_at"
                )
            if refunded_at is not None:
                raise ValueError(
                    "refunded_at is only allowed for refunded payments"
                )
        elif completed_at is not None or refunded_at is not None:
            raise ValueError(
                "completed_at and refunded_at are only allowed for "
                "completed or refunded payments"
            )
        return

    if status is PaymentStatus.REFUNDED:
        if "completed_at" in fields and completed_at is None:
            raise ValueError(
                "refunded payments require completed_at to be set"
            )
        if "refunded_at" in fields and refunded_at is None:
            raise ValueError(
                "refunded payments require refunded_at to be set"
            )
    elif status is PaymentStatus.COMPLETED:
        if "completed_at" in fields and completed_at is None:
            raise ValueError(
                "completed payments require completed_at to be set"
            )
    elif status in (
        PaymentStatus.PENDING,
        PaymentStatus.FAILED,
        PaymentStatus.CANCELLED,
    ):
        if completed_at is not None or refunded_at is not None:
            raise ValueError(
                "completed_at and refunded_at are not allowed for "
                f"{status.value} payments"
            )
    if refunded_at is not None and "completed_at" in fields:
        if completed_at is None:
            raise ValueError("refunded_at requires completed_at to be set")


class PaymentCreateSchema(ApiSchema):
    user_id: UUID
    credits: PositiveInt
    stars_amount: PositiveInt
    payload: Text255Field
    status: PaymentStatus = PaymentStatus.PENDING
    telegram_payment_charge_id: Text255Field | None = None
    provider_payment_charge_id: Text255Field | None = None
    payment_link: UrlField | None = None
    payer_telegram_id: PositiveBigInt | None = None
    telegram_bot_id: PositiveBigInt | None = None
    completed_at: AwareDatetime | None = None
    refunded_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_state(self) -> "PaymentCreateSchema":
        _validate_payment_state(
            status=self.status,
            completed_at=self.completed_at,
            refunded_at=self.refunded_at,
            fields=None,
        )
        return self


class PaymentUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset(
        {"credits", "stars_amount", "payload", "status"}
    )

    credits: PositiveInt | None = None
    stars_amount: PositiveInt | None = None
    payload: Text255Field | None = None
    status: PaymentStatus | None = None
    telegram_payment_charge_id: Text255Field | None = None
    provider_payment_charge_id: Text255Field | None = None
    payment_link: UrlField | None = None
    payer_telegram_id: PositiveBigInt | None = None
    telegram_bot_id: PositiveBigInt | None = None
    completed_at: AwareDatetime | None = None
    refunded_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_state(self) -> "PaymentUpdateSchema":
        _validate_payment_state(
            status=self.status,
            completed_at=self.completed_at,
            refunded_at=self.refunded_at,
            fields=set(self.model_fields_set),
        )
        return self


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
