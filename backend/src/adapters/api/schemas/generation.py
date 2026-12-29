from datetime import datetime
from uuid import UUID

from pydantic import AwareDatetime, Field

from adapters.api.schemas.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.fields import (
    BigIntField,
    DescriptionField,
    NonNegativeInt,
    Text255Field,
    UrlField,
)
from domain.enums import GenerationStatus, GenerationType


class GenerationCreateSchema(ApiSchema):
    user_id: UUID
    type: GenerationType
    status: GenerationStatus = GenerationStatus.PENDING
    prompt: str | None = Field(default=None, min_length=1, max_length=1024)
    input_image_url: UrlField | None = None
    character_id: UUID | None = None
    animation_id: UUID | None = None
    credits_spent: NonNegativeInt = 0
    runpod_job_id: Text255Field | None = None
    runpod_endpoint_id: Text255Field | None = None
    seed: BigIntField | None = None
    error: DescriptionField | None = None
    completed_at: AwareDatetime | None = None


class UserGenerationCreateSchema(ApiSchema):
    type: GenerationType
    status: GenerationStatus = GenerationStatus.PENDING
    prompt: str | None = Field(default=None, min_length=1, max_length=1024)
    input_image_url: UrlField | None = None
    character_id: UUID | None = None
    animation_id: UUID | None = None
    credits_spent: NonNegativeInt = 0
    runpod_job_id: Text255Field | None = None
    runpod_endpoint_id: Text255Field | None = None
    seed: BigIntField | None = None
    error: DescriptionField | None = None
    completed_at: AwareDatetime | None = None


class GenerationUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset({"type", "status", "credits_spent"})

    type: GenerationType | None = None
    status: GenerationStatus | None = None
    prompt: str | None = Field(default=None, min_length=1, max_length=1024)
    input_image_url: UrlField | None = None
    character_id: UUID | None = None
    animation_id: UUID | None = None
    credits_spent: NonNegativeInt | None = None
    runpod_job_id: Text255Field | None = None
    runpod_endpoint_id: Text255Field | None = None
    seed: BigIntField | None = None
    error: DescriptionField | None = None
    completed_at: AwareDatetime | None = None


class GenerationSchema(ApiSchema):
    id: UUID
    user_id: UUID
    type: GenerationType
    status: GenerationStatus
    prompt: str | None = Field(default=None, max_length=1024)
    input_image_url: str | None = None
    character_id: UUID | None = None
    animation_id: UUID | None = None
    credits_spent: int = Field(ge=0)
    runpod_job_id: str | None = None
    runpod_endpoint_id: str | None = None
    seed: int | None = None
    error: str | None = Field(default=None, max_length=500)
    completed_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
