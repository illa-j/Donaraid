from datetime import UTC, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import AwareDatetime, Field, model_validator

from adapters.api.schemas.common.base import ApiSchema
from adapters.api.schemas.common.fields import (
    AmountField,
    CurrencyField,
    NameField,
    NonNegativeBigInt,
    PositiveInt,
    Text255Field,
)
from domain.entities import IncomingLiveEvent, LiveEventIngestionResult
from domain.enums import (
    LiveEventStatus,
    LiveEventType,
    LivePlatform,
)


class LiveEventIngestSchema(ApiSchema):
    event_id: Text255Field | None = None
    type: LiveEventType
    event_key: NameField
    event_name: NameField | None = None
    occurred_at: AwareDatetime = Field(default_factory=lambda: datetime.now(UTC))
    actor_external_id: Text255Field | None = None
    actor_username: Text255Field | None = None
    actor_display_name: Text255Field | None = None
    quantity: PositiveInt | None = None
    coin_value: NonNegativeBigInt | None = None
    amount: AmountField | None = None
    currency: CurrencyField | None = None

    @model_validator(mode="after")
    def validate_money(self) -> LiveEventIngestSchema:
        if (self.amount is None) != (self.currency is None):
            raise ValueError("amount and currency must be provided together")
        return self

    def to_incoming(self) -> IncomingLiveEvent:
        return IncomingLiveEvent(
            event_type=self.type,
            event_key=self.event_key,
            event_name=self.event_name,
            external_event_id=self.event_id,
            actor_external_id=self.actor_external_id,
            actor_username=self.actor_username,
            actor_display_name=self.actor_display_name,
            quantity=self.quantity,
            coin_value=self.coin_value,
            amount=self.amount,
            currency=self.currency,
            occurred_at=self.occurred_at,
        )


class LiveEventIngestResponseSchema(ApiSchema):
    event_id: UUID
    status: LiveEventStatus
    duplicate: bool
    actions_created: int

    @classmethod
    def from_result(
        cls, result: LiveEventIngestionResult
    ) -> LiveEventIngestResponseSchema:
        return cls(
            event_id=result.event.id,
            status=result.event.status,
            duplicate=result.duplicate,
            actions_created=result.actions_created,
        )


class LiveEventSchema(ApiSchema):
    id: UUID
    overlay_id: UUID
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
    status: LiveEventStatus
    occurred_at: datetime
    processed_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
