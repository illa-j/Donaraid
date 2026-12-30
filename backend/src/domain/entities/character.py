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
    rig_fbx_url: str | None = None
    rigged_model_url: str | None = None
    is_rigged: bool = False
    asset_meta: dict[str, object] | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
