from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Admin:
    id: UUID
    username: str
    hashed_password: str
    is_owner: bool = False
    created_at: datetime | None = None
    updated_at: datetime | None = None
