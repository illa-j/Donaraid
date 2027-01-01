from datetime import datetime
from uuid import UUID

from pydantic import Field, model_validator

from adapters.api.schemas.common.base import ApiSchema
from domain.enums import TransactionType


def _validate_amount_for_type(transaction_type: TransactionType, amount: int) -> None:
    if transaction_type in (
        TransactionType.TOP_UP,
        TransactionType.REFUND,
        TransactionType.BONUS,
    ):
        if amount <= 0:
            raise ValueError(f"{transaction_type.value} amount must be positive")
    elif transaction_type is TransactionType.SPEND:
        if amount >= 0:
            raise ValueError("spend amount must be negative")
    elif amount == 0:
        raise ValueError("adjustment amount cannot be zero")


class TransactionSchema(ApiSchema):
    id: UUID
    wallet_id: UUID
    type: TransactionType
    amount: int
    balance_after: int = Field(ge=0)
    description: str | None = Field(default=None, max_length=500)
    payment_id: UUID | None = None
    generation_id: UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @model_validator(mode="after")
    def validate_amount(self) -> TransactionSchema:
        _validate_amount_for_type(self.type, self.amount)
        return self
