from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Wallet:
    id: UUID
    user_id: UUID
    balance: int = 0
    created_at: datetime | None = None
    updated_at: datetime | None = None
