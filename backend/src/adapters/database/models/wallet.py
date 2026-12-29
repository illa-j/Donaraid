import uuid
from typing import TYPE_CHECKING

from sqlalchemy import UUID, CheckConstraint, ForeignKey, text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models.base import Base, TimestampMixin
from adapters.database.types import BIGINT, UUID_PRIMARY_KEY
from domain.entities import Wallet
from domain.validators import NumberValidator

if TYPE_CHECKING:
    from adapters.database.models.transaction import TransactionModel
    from adapters.database.models.user import UserModel


class WalletModel(TimestampMixin, Base):
    __tablename__ = "wallets"
    __table_args__ = (
        CheckConstraint("balance >= 0", name="ck_wallets_balance_non_negative"),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID,
        ForeignKey("users.id", ondelete="CASCADE"),
        unique=True,
        index=True,
    )
    balance: Mapped[BIGINT] = mapped_column(
        default=0,
        server_default=text("0"),
    )

    user: Mapped[UserModel] = relationship("UserModel", back_populates="wallet")
    transactions: Mapped[list[TransactionModel]] = relationship(
        "TransactionModel",
        back_populates="wallet",
        cascade="all, delete-orphan",
    )

    @validates("balance")
    def validate_balance(self, key: str, value: int) -> int:
        return int(NumberValidator.validate_number(key, value, ge=0))

    def to_entity(self) -> Wallet:
        return Wallet(
            id=self.id,
            user_id=self.user_id,
            balance=self.balance,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, wallet: Wallet) -> "WalletModel":
        return cls(
            id=wallet.id,
            user_id=wallet.user_id,
            balance=wallet.balance,
            created_at=wallet.created_at,
            updated_at=wallet.updated_at,
        )
