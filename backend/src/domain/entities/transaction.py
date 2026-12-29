from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from domain.enums import TransactionType


@dataclass
class Transaction:
    id: UUID
    wallet_id: UUID
    type: TransactionType
    amount: int
    balance_after: int
    description: str | None = None
    payment_id: UUID | None = None
    generation_id: UUID | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
