from datetime import datetime
from uuid import UUID

from pydantic import Field

from adapters.api.schemas.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.fields import NonNegativeBigInt


class WalletCreateSchema(ApiSchema):
    user_id: UUID
    balance: NonNegativeBigInt = 0


class WalletUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset({"balance"})

    balance: NonNegativeBigInt | None = None


class WalletSchema(ApiSchema):
    id: UUID
    user_id: UUID
    balance: int = Field(ge=0)
    created_at: datetime | None
    updated_at: datetime | None
