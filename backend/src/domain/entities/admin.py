from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Admin:
    id: UUID | None = None
    username: str | None = None
    hashed_password: str | None = None
    is_owner: bool = False
    password: str | None = None
    new_password: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
