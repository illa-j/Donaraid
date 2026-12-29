from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from domain.enums import GenerationStatus, GenerationType


@dataclass
class Generation:
    id: UUID
    user_id: UUID
    type: GenerationType
    status: GenerationStatus = GenerationStatus.PENDING
    prompt: str | None = None
    input_image_url: str | None = None
    character_id: UUID | None = None
    animation_id: UUID | None = None
    credits_spent: int = 0
    runpod_job_id: str | None = None
    runpod_endpoint_id: str | None = None
    seed: int | None = None
    error: str | None = None
    completed_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
