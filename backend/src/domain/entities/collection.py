from dataclasses import dataclass, field
from datetime import datetime
from uuid import UUID


@dataclass
class Collection:
    id: UUID
    user_id: UUID
    name: str
    description: str | None = None
    is_public: bool = False
    character_ids: list[UUID] = field(default_factory=list)
    created_at: datetime | None = None
    updated_at: datetime | None = None
