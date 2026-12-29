from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Collection:
    id: UUID
    user_id: UUID
    name: str
    description: str | None = None
    is_public: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None
