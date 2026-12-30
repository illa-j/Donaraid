from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class Animation:
    id: UUID
    character_id: UUID
    name: str
    file_url: str
    description: str | None = None
    duration_ms: int | None = None
    clip_name: str | None = None
    is_loop: bool = False
    asset_meta: dict[str, object] | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
