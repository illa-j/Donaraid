from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import AwareDatetime, Field, model_validator

from adapters.api.schemas.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.fields import (
    AmountField,
    CurrencyField,
    NameField,
    NonNegativeBigInt,
    PositiveInt,
    Text255Field,
)
from domain.enums import (
    LiveEventStatus,
    LiveEventType,
    LivePlatform,
)


class LiveEventCreateSchema(ApiSchema):
    session_id: UUID
    platform: LivePlatform
    event_type: LiveEventType
    event_key: NameField
    event_name: NameField
    occurred_at: AwareDatetime = Field(
        default_factory=lambda: datetime.now(UTC)
    )
    external_event_id: Text255Field | None = None
    actor_external_id: Text255Field | None = None
    actor_username: Text255Field | None = None
    actor_display_name: Text255Field | None = None
    quantity: PositiveInt | None = None
    coin_value: NonNegativeBigInt | None = None
    amount: AmountField | None = None
    currency: CurrencyField | None = None
    trigger_id: UUID | None = None
    status: LiveEventStatus = LiveEventStatus.RECEIVED
    processed_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_money_and_dates(self) -> "LiveEventCreateSchema":
        if (self.amount is None) != (self.currency is None):
            raise ValueError("amount and currency must be provided together")
        if (
            self.processed_at is not None
            and self.processed_at < self.occurred_at
        ):
            raise ValueError(
                "processed_at cannot be earlier than occurred_at"
            )
        return self


class LiveEventUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset(
        {"event_key", "event_name", "occurred_at", "status"}
    )

    event_key: NameField | None = None
    event_name: NameField | None = None
    occurred_at: AwareDatetime | None = None
    external_event_id: Text255Field | None = None
    actor_external_id: Text255Field | None = None
    actor_username: Text255Field | None = None
    actor_display_name: Text255Field | None = None
    quantity: PositiveInt | None = None
    coin_value: NonNegativeBigInt | None = None
    amount: AmountField | None = None
    currency: CurrencyField | None = None
    trigger_id: UUID | None = None
    status: LiveEventStatus | None = None
    processed_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_money_and_dates(self) -> "LiveEventUpdateSchema":
        fields = self.model_fields_set
        if {"amount", "currency"} <= fields:
            if (self.amount is None) != (self.currency is None):
                raise ValueError(
                    "amount and currency must be provided together"
                )
        if {"occurred_at", "processed_at"} <= fields:
            assert self.occurred_at is not None
            if (
                self.processed_at is not None
                and self.processed_at < self.occurred_at
            ):
                raise ValueError(
                    "processed_at cannot be earlier than occurred_at"
                )
        return self


class LiveEventSchema(ApiSchema):
    id: UUID
    session_id: UUID
    platform: LivePlatform
    event_type: LiveEventType
    external_event_id: str | None = None
    event_key: str = Field(min_length=1, max_length=100)
    event_name: str = Field(min_length=1, max_length=100)
    actor_external_id: str | None = None
    actor_username: str | None = None
    actor_display_name: str | None = None
    quantity: int | None = Field(default=None, ge=1)
    coin_value: int | None = Field(default=None, ge=0)
    amount: Decimal | None = Field(
        default=None,
        gt=0,
        max_digits=18,
        decimal_places=2,
        allow_inf_nan=False,
    )
    currency: str | None = Field(default=None, min_length=3, max_length=8)
    trigger_id: UUID | None = None
    status: LiveEventStatus
    occurred_at: datetime
    processed_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
