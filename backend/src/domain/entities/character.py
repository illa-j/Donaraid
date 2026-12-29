from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Character:
    id: UUID
    user_id: UUID
    name: str
    model_url: str
    description: str | None = None
    preview_url: str | None = None
    is_public: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None
