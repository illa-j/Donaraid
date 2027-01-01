from dataclasses import dataclass, field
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
    provider: str | None = None
    stage: str | None = None
    progress: int | None = None
    duration_seconds: int | None = None
    duration_ms: int | None = None
    clip_name: str | None = None
    is_loop: bool | None = None
    result: dict[str, object] | None = None
    seed: int | None = None
    error: str | None = None
    completed_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
    idempotency_key: str | None = None


@dataclass(frozen=True)
class GenerationImageInput:
    """Normalized, short-lived reference image passed directly to the worker."""

    image_base64: str
    image_mime: str
    image_sha256: str
    size_bytes: int


@dataclass
class GenerationDraft:
    type: GenerationType
    provider: str | None = None
    prompt: str | None = None
    input_image: GenerationImageInput | None = None
    input_image_url: str | None = None
    character_id: UUID | None = None
    duration_seconds: int | None = None
    clip_name: str | None = None
    is_loop: bool | None = None


@dataclass
class GenerationResultUpload:
    """Worker callback payload: parsed metadata plus small binary artifacts."""

    meta: dict[str, object] = field(default_factory=dict)
    files: dict[str, bytes] = field(default_factory=dict)


@dataclass
class ProviderJobStatus:
    job_id: str
    status: str
    output: dict[str, object] | None = None
    error: str | None = None
    progress: int | None = None


@dataclass(frozen=True)
class NormalizedImage:
    data: bytes
    content_type: str
    width: int
    height: int
    sha256: str
