import uuid
from typing import TYPE_CHECKING

from sqlalchemy import UUID, CheckConstraint, Enum, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models import Base, TimestampMixin
from adapters.database.types import (
    BIGINT,
    STRING_255,
    STRING_1024,
    TIMESTAMPTZ,
    UUID_PRIMARY_KEY,
)
from domain.entities import Payment
from domain.enums import PaymentStatus
from domain.validators import NumberValidator, TextValidator

if TYPE_CHECKING:
    from adapters.database.models.transaction import TransactionModel
    from adapters.database.models.user import UserModel


class PaymentModel(TimestampMixin, Base):
    """Telegram Stars invoice and its payment status."""

    __tablename__ = "payments"
    __table_args__ = (
        Index("ix_payments_stats_created", "created_at"),
        Index(
            "uq_payments_pending_per_user",
            "user_id",
            unique=True,
            postgresql_where=text("status = 'pending'"),
        ),
        CheckConstraint("credits > 0", name="ck_payments_credits_positive"),
        CheckConstraint("stars_amount > 0", name="ck_payments_stars_amount_positive"),
        CheckConstraint("length(payload) > 0", name="ck_payments_payload_not_empty"),
        CheckConstraint(
            "completed_at IS NULL OR completed_at >= created_at",
            name="ck_payments_completed_after_created",
        ),
        CheckConstraint(
            "refunded_at IS NULL OR completed_at IS NOT NULL",
            name="ck_payments_refunded_requires_completed",
        ),
        CheckConstraint(
            "refunded_at IS NULL OR refunded_at >= completed_at",
            name="ck_payments_refunded_after_completed",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    user: Mapped[UserModel] = relationship("UserModel", back_populates="payments")

    credits: Mapped[int]
    stars_amount: Mapped[int]
    payload: Mapped[STRING_255] = mapped_column(unique=True, index=True)

    status: Mapped[PaymentStatus] = mapped_column(
        Enum(
            PaymentStatus,
            values_callable=lambda enum: [item.value for item in enum],
            name="payment_status",
        ),
        default=PaymentStatus.PENDING,
        server_default=PaymentStatus.PENDING.value,
    )

    telegram_payment_charge_id: Mapped[STRING_255 | None] = mapped_column(
        unique=True, index=True, nullable=True
    )
    provider_payment_charge_id: Mapped[STRING_255 | None] = mapped_column(nullable=True)
    payment_link: Mapped[STRING_1024 | None] = mapped_column(nullable=True)
    payer_telegram_id: Mapped[BIGINT | None] = mapped_column(nullable=True)
    telegram_bot_id: Mapped[BIGINT | None] = mapped_column(nullable=True)

    completed_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)
    refunded_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)

    transactions: Mapped[list[TransactionModel]] = relationship(
        "TransactionModel", back_populates="payment"
    )

    @validates("credits", "stars_amount")
    def validate_positive_numbers(self, key: str, value: int) -> int:
        return int(NumberValidator.validate_number(key, value, ge=1))

    @validates("payload")
    def validate_payload(self, key: str, value: str) -> str:
        return (
            TextValidator.validate_text(key, value, min_length=1, max_length=255) or ""
        )

    @validates("telegram_payment_charge_id", "provider_payment_charge_id")
    def validate_charge_id(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, min_length=1, max_length=255, allow_none=True
        )

    @validates("payment_link")
    def validate_payment_link(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_url(
            value, field_name="Payment link", max_length=1024, allow_none=True
        )

    def to_entity(self) -> Payment:
        return Payment(
            id=self.id,
            user_id=self.user_id,
            credits=self.credits,
            stars_amount=self.stars_amount,
            payload=self.payload,
            status=self.status,
            telegram_payment_charge_id=self.telegram_payment_charge_id,
            provider_payment_charge_id=self.provider_payment_charge_id,
            payment_link=self.payment_link,
            payer_telegram_id=self.payer_telegram_id,
            telegram_bot_id=self.telegram_bot_id,
            completed_at=self.completed_at,
            refunded_at=self.refunded_at,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, payment: Payment) -> PaymentModel:
        return cls(
            id=payment.id,
            user_id=payment.user_id,
            credits=payment.credits,
            stars_amount=payment.stars_amount,
            payload=payment.payload,
            status=payment.status,
            telegram_payment_charge_id=payment.telegram_payment_charge_id,
            provider_payment_charge_id=payment.provider_payment_charge_id,
            payment_link=payment.payment_link,
            payer_telegram_id=payment.payer_telegram_id,
            telegram_bot_id=payment.telegram_bot_id,
            completed_at=payment.completed_at,
            refunded_at=payment.refunded_at,
            created_at=payment.created_at,
            updated_at=payment.updated_at,
        )
