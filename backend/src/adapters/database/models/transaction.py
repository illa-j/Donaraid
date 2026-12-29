import uuid
from typing import TYPE_CHECKING

from sqlalchemy import UUID, CheckConstraint, Enum, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models.base import Base, TimestampMixin
from adapters.database.types import BIGINT, STRING_500, UUID_PRIMARY_KEY
from domain.entities import Transaction
from domain.enums import TransactionType
from domain.validators import NumberValidator, TextValidator

if TYPE_CHECKING:
    from adapters.database.models.generation import GenerationModel
    from adapters.database.models.payment import PaymentModel
    from adapters.database.models.wallet import WalletModel


class TransactionModel(TimestampMixin, Base):
    """Wallet ledger entry.

    ``amount`` is signed: positive values credit the wallet (top-up, refund,
    bonus) and negative values debit it (spend). ``balance_after`` is a
    snapshot of the wallet balance after the operation.
    """

    __tablename__ = "transactions"
    __table_args__ = (
        Index("ix_transactions_wallet_created", "wallet_id", "created_at"),
        Index("ix_transactions_stats_created", "created_at"),
        Index(
            "uq_transactions_payment_top_up",
            "payment_id",
            unique=True,
            postgresql_where=text("type = 'top_up' AND payment_id IS NOT NULL"),
        ),
        CheckConstraint("amount <> 0", name="ck_transactions_amount_non_zero"),
        CheckConstraint(
            "balance_after >= 0",
            name="ck_transactions_balance_after_non_negative",
        ),
        CheckConstraint(
            "(type IN ('top_up', 'refund', 'bonus') AND amount > 0) "
            "OR (type = 'spend' AND amount < 0) "
            "OR (type = 'adjustment' AND amount <> 0)",
            name="ck_transactions_amount_matches_type",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    wallet_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("wallets.id", ondelete="CASCADE")
    )
    wallet: Mapped[WalletModel] = relationship(
        "WalletModel", back_populates="transactions"
    )

    type: Mapped[TransactionType] = mapped_column(
        Enum(
            TransactionType,
            values_callable=lambda enum: [item.value for item in enum],
            name="transaction_type",
        ),
    )
    amount: Mapped[BIGINT]
    balance_after: Mapped[BIGINT]
    description: Mapped[STRING_500 | None] = mapped_column(nullable=True)

    payment_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID,
        ForeignKey("payments.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    payment: Mapped[PaymentModel | None] = relationship(
        "PaymentModel", back_populates="transactions"
    )
    generation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID,
        ForeignKey("generations.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    generation: Mapped[GenerationModel | None] = relationship("GenerationModel")

    @validates("amount")
    def validate_amount(self, key: str, value: int) -> int:
        return int(NumberValidator.validate_number(key, value, ne=0))

    @validates("balance_after")
    def validate_balance_after(self, key: str, value: int) -> int:
        return int(NumberValidator.validate_number(key, value, ge=0))

    @validates("description")
    def validate_description(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, max_length=500, allow_none=True
        )

    def to_entity(self) -> Transaction:
        return Transaction(
            id=self.id,
            wallet_id=self.wallet_id,
            type=self.type,
            amount=self.amount,
            balance_after=self.balance_after,
            description=self.description,
            payment_id=self.payment_id,
            generation_id=self.generation_id,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, transaction: Transaction) -> "TransactionModel":
        return cls(
            id=transaction.id,
            wallet_id=transaction.wallet_id,
            type=transaction.type,
            amount=transaction.amount,
            balance_after=transaction.balance_after,
            description=transaction.description,
            payment_id=transaction.payment_id,
            generation_id=transaction.generation_id,
            created_at=transaction.created_at,
            updated_at=transaction.updated_at,
        )
