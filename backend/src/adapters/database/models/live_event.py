import uuid
from decimal import Decimal
from typing import TYPE_CHECKING

from sqlalchemy import (
    UUID,
    CheckConstraint,
    ForeignKey,
    Index,
    Numeric,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models import Base, TimestampMixin
from adapters.database.types import (
    BIGINT,
    LIVE_EVENT_STATUS,
    LIVE_EVENT_TYPE,
    LIVE_PLATFORM,
    STRING_8,
    STRING_100,
    STRING_255,
    TIMESTAMPTZ,
    UUID_PRIMARY_KEY,
)
from domain.entities import LiveEvent
from domain.enums import (
    LiveEventStatus,
    LiveEventType,
    LivePlatform,
)
from domain.validators import NumberValidator, TextValidator

if TYPE_CHECKING:
    from adapters.database.models.live_trigger import LiveTriggerModel
    from adapters.database.models.stream_session import StreamSessionModel


class LiveEventModel(TimestampMixin, Base):
    __tablename__ = "live_events"
    __table_args__ = (
        UniqueConstraint(
            "session_id",
            "external_event_id",
            name="uq_live_events_session_external",
        ),
        Index("ix_live_events_session_occurred", "session_id", "occurred_at"),
        Index(
            "ix_live_events_trigger_status_occurred",
            "trigger_id",
            "status",
            "occurred_at",
        ),
        CheckConstraint(
            "length(event_key) > 0",
            name="ck_live_events_event_key_not_empty",
        ),
        CheckConstraint(
            "length(event_name) > 0",
            name="ck_live_events_event_name_not_empty",
        ),
        CheckConstraint(
            "quantity IS NULL OR quantity > 0",
            name="ck_live_events_quantity_positive",
        ),
        CheckConstraint(
            "coin_value IS NULL OR coin_value >= 0",
            name="ck_live_events_coin_value_non_negative",
        ),
        CheckConstraint(
            "amount IS NULL OR amount > 0",
            name="ck_live_events_amount_positive",
        ),
        CheckConstraint(
            "currency IS NULL OR length(currency) > 0",
            name="ck_live_events_currency_not_empty",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    session_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("stream_sessions.id", ondelete="CASCADE"), index=True
    )
    session: Mapped[StreamSessionModel] = relationship(
        "StreamSessionModel", back_populates="events"
    )

    platform: Mapped[LivePlatform] = mapped_column(LIVE_PLATFORM)
    event_type: Mapped[LiveEventType] = mapped_column(LIVE_EVENT_TYPE)
    external_event_id: Mapped[STRING_255 | None] = mapped_column(nullable=True)
    event_key: Mapped[STRING_100]
    event_name: Mapped[STRING_100]

    actor_external_id: Mapped[STRING_255 | None] = mapped_column(nullable=True)
    actor_username: Mapped[STRING_255 | None] = mapped_column(nullable=True)
    actor_display_name: Mapped[STRING_255 | None] = mapped_column(nullable=True)

    quantity: Mapped[int | None] = mapped_column(nullable=True)
    coin_value: Mapped[BIGINT | None] = mapped_column(nullable=True)
    amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 2), nullable=True)
    currency: Mapped[STRING_8 | None] = mapped_column(nullable=True)

    trigger_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID,
        ForeignKey("live_triggers.id", ondelete="SET NULL"),
        nullable=True,
    )
    trigger: Mapped[LiveTriggerModel | None] = relationship(
        "LiveTriggerModel", back_populates="events"
    )

    status: Mapped[LiveEventStatus] = mapped_column(
        LIVE_EVENT_STATUS,
        default=LiveEventStatus.RECEIVED,
        server_default=LiveEventStatus.RECEIVED.value,
    )
    occurred_at: Mapped[TIMESTAMPTZ] = mapped_column(server_default=func.now())
    processed_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)

    @validates("event_key", "event_name")
    def validate_event_text(self, key: str, value: str) -> str:
        return (
            TextValidator.validate_text(key, value, min_length=1, max_length=100) or ""
        )

    @validates(
        "external_event_id",
        "actor_external_id",
        "actor_username",
        "actor_display_name",
    )
    def validate_optional_text(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, min_length=1, max_length=255, allow_none=True
        )

    @validates("quantity")
    def validate_quantity(self, key: str, value: int | None) -> int | None:
        if value is None:
            return None
        return int(NumberValidator.validate_number(key, value, ge=1))

    @validates("coin_value")
    def validate_coin_value(self, key: str, value: int | None) -> int | None:
        if value is None:
            return None
        return int(NumberValidator.validate_number(key, value, ge=0))

    @validates("amount")
    def validate_amount(self, key: str, value: Decimal | None) -> Decimal | None:
        if value is None:
            return None
        NumberValidator.validate_number(key, value, gt=0)
        return value

    @validates("currency")
    def validate_currency(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, min_length=1, max_length=8, allow_none=True
        )

    def to_entity(self) -> LiveEvent:
        return LiveEvent(
            id=self.id,
            session_id=self.session_id,
            platform=self.platform,
            event_type=self.event_type,
            external_event_id=self.external_event_id,
            event_key=self.event_key,
            event_name=self.event_name,
            actor_external_id=self.actor_external_id,
            actor_username=self.actor_username,
            actor_display_name=self.actor_display_name,
            quantity=self.quantity,
            coin_value=self.coin_value,
            amount=self.amount,
            currency=self.currency,
            trigger_id=self.trigger_id,
            status=self.status,
            occurred_at=self.occurred_at,
            processed_at=self.processed_at,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, event: LiveEvent) -> LiveEventModel:
        return cls(
            id=event.id,
            session_id=event.session_id,
            platform=event.platform,
            event_type=event.event_type,
            external_event_id=event.external_event_id,
            event_key=event.event_key,
            event_name=event.event_name,
            actor_external_id=event.actor_external_id,
            actor_username=event.actor_username,
            actor_display_name=event.actor_display_name,
            quantity=event.quantity,
            coin_value=event.coin_value,
            amount=event.amount,
            currency=event.currency,
            trigger_id=event.trigger_id,
            status=event.status,
            occurred_at=event.occurred_at,
            processed_at=event.processed_at,
            created_at=event.created_at,
            updated_at=event.updated_at,
        )
