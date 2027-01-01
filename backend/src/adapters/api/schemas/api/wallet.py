from datetime import datetime
from uuid import UUID

from pydantic import Field, model_validator

from adapters.api.schemas.common.base import ApiSchema
from adapters.api.schemas.common.fields import (
    BIGINT_MAX,
    BigIntField,
    Text255Field,
)


class WalletAdjustmentSchema(ApiSchema):
    amount: BigIntField
    reason: Text255Field

    @model_validator(mode="after")
    def validate_amount(self) -> WalletAdjustmentSchema:
        if self.amount == 0:
            raise ValueError("amount cannot be zero")
        if not -BIGINT_MAX <= self.amount <= BIGINT_MAX:
            raise ValueError("amount is out of range")
        return self


class WalletSchema(ApiSchema):
    id: UUID
    user_id: UUID
    balance: int = Field(ge=0)
    created_at: datetime | None
    updated_at: datetime | None
