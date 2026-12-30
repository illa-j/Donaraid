from sqlalchemy import CheckConstraint, Integer, text
from sqlalchemy.orm import Mapped, mapped_column

from adapters.database.models import Base, TimestampMixin
from adapters.database.types import STRING_64


class PaymentSyncStateModel(TimestampMixin, Base):
    """Persistent cursor for external payment reconciliation streams."""

    __tablename__ = "payment_sync_state"
    __table_args__ = (
        CheckConstraint(
            "next_offset >= 0",
            name="ck_payment_sync_state_next_offset_non_negative",
        ),
    )

    provider: Mapped[STRING_64] = mapped_column(primary_key=True)
    next_offset: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
    )
