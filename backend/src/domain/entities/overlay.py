from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Overlay:
    id: UUID
    user_id: UUID
    character_id: UUID
    channel_id: UUID
    token: str
    is_active: bool = True
    ingest_token_hash: str | None = None
    ingest_token_created_at: datetime | None = None
    ingest_token_last_used_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    ingest_token: str | None = None
