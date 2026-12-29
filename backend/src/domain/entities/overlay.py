from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Overlay:
    id: UUID
    user_id: UUID
    character_id: UUID
    token: str
    is_active: bool = True
    created_at: datetime | None = None
    updated_at: datetime | None = None
