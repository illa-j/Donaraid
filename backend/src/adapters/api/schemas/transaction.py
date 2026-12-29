from datetime import datetime
from uuid import UUID

from pydantic import Field, model_validator

from adapters.api.schemas.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.fields import (
    BigIntField,
    DescriptionField,
    NonNegativeBigInt,
)
from domain.enums import TransactionType


def _validate_amount_for_type(
    transaction_type: TransactionType, amount: int
) -> None:
    if transaction_type in (
        TransactionType.TOP_UP,
        TransactionType.REFUND,
        TransactionType.BONUS,
    ):
        if amount <= 0:
            raise ValueError(
                f"{transaction_type.value} amount must be positive"
            )
    elif transaction_type is TransactionType.SPEND:
        if amount >= 0:
            raise ValueError("spend amount must be negative")
    elif amount == 0:
        raise ValueError("adjustment amount cannot be zero")


class TransactionCreateSchema(ApiSchema):
    wallet_id: UUID
    type: TransactionType
    amount: BigIntField
    balance_after: NonNegativeBigInt
    description: DescriptionField | None = None
    payment_id: UUID | None = None
    generation_id: UUID | None = None

    @model_validator(mode="after")
    def validate_amount(self) -> "TransactionCreateSchema":
        _validate_amount_for_type(self.type, self.amount)
        return self


class TransactionUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset({"type", "amount", "balance_after"})

    type: TransactionType | None = None
    amount: BigIntField | None = None
    balance_after: NonNegativeBigInt | None = None
    description: DescriptionField | None = None
    payment_id: UUID | None = None
    generation_id: UUID | None = None

    @model_validator(mode="after")
    def validate_amount(self) -> "TransactionUpdateSchema":
        fields = self.model_fields_set
        if "amount" in fields and self.amount == 0:
            raise ValueError("amount cannot be zero")
        if {"type", "amount"} <= fields:
            assert self.type is not None
            assert self.amount is not None
            _validate_amount_for_type(self.type, self.amount)
        return self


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
    def validate_amount(self) -> "TransactionSchema":
        _validate_amount_for_type(self.type, self.amount)
        return self
