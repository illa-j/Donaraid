from datetime import datetime
from typing import Annotated, Any, Literal
from uuid import UUID

from pydantic import AwareDatetime, Field, model_validator

from adapters.schemas.common.base import ApiSchema, PartialUpdateSchema
from adapters.schemas.common.fields import (
    BigIntField,
    ClipNameField,
    DescriptionField,
    NonNegativeInt,
    Text255Field,
    UrlField,
)
from domain.entities import GenerationDraft
from domain.enums import GenerationProvider, GenerationStatus, GenerationType
from domain.validators.generation import (
    DEFAULT_MAX_DURATION_SECONDS,
    DEFAULT_MAX_PROMPT_LENGTH,
    DEFAULT_MIN_DURATION_SECONDS,
)


class CharacterGenerationCreateSchema(ApiSchema):
    type: Literal[GenerationType.CHARACTER]
    provider: GenerationProvider
    prompt: str = Field(min_length=1, max_length=DEFAULT_MAX_PROMPT_LENGTH)
    input_image_url: UrlField

    @model_validator(mode="after")
    def validate_provider(self) -> CharacterGenerationCreateSchema:
        if self.provider not in (
            GenerationProvider.HUNYUAN,
            GenerationProvider.HY3D36,
        ):
            raise ValueError("provider must be hunyuan or hy3d36")
        return self

    def to_draft(self) -> GenerationDraft:
        return GenerationDraft(
            type=GenerationType.CHARACTER,
            provider=self.provider.value,
            prompt=self.prompt,
            input_image_url=self.input_image_url,
        )


class AnimationGenerationCreateSchema(ApiSchema):
    type: Literal[GenerationType.ANIMATION]
    prompt: str = Field(min_length=1, max_length=DEFAULT_MAX_PROMPT_LENGTH)
    character_id: UUID
    duration_seconds: int = Field(
        ge=DEFAULT_MIN_DURATION_SECONDS, le=DEFAULT_MAX_DURATION_SECONDS
    )
    clip_name: ClipNameField
    is_loop: bool = False

    def to_draft(self) -> GenerationDraft:
        return GenerationDraft(
            type=GenerationType.ANIMATION,
            prompt=self.prompt,
            character_id=self.character_id,
            duration_seconds=self.duration_seconds,
            clip_name=self.clip_name,
            is_loop=self.is_loop,
        )


UserGenerationCreateSchema = Annotated[
    CharacterGenerationCreateSchema | AnimationGenerationCreateSchema,
    Field(discriminator="type"),
]


class GenerationCreateSchema(ApiSchema):
    """Admin-only generation create payload (service-owned fields allowed)."""

    user_id: UUID
    type: GenerationType
    provider: GenerationProvider | None = None
    prompt: str | None = Field(default=None, min_length=1, max_length=1024)
    input_image_url: UrlField | None = None
    character_id: UUID | None = None
    animation_id: UUID | None = None
    duration_seconds: int | None = Field(default=None, ge=1, le=60)
    clip_name: ClipNameField | None = None
    is_loop: bool | None = None
    status: GenerationStatus = GenerationStatus.PENDING
    credits_spent: NonNegativeInt = 0
    runpod_job_id: Text255Field | None = None
    runpod_endpoint_id: Text255Field | None = None
    stage: str | None = Field(default=None, min_length=1, max_length=64)
    progress: int | None = Field(default=None, ge=0, le=100)
    duration_ms: int | None = Field(default=None, ge=0)
    result: dict[str, Any] | None = None
    seed: BigIntField | None = None
    error: DescriptionField | None = None
    completed_at: AwareDatetime | None = None


class GenerationUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset({"type", "status", "credits_spent"})

    type: GenerationType | None = None
    status: GenerationStatus | None = None
    credits_spent: NonNegativeInt | None = None
    provider: GenerationProvider | None = None
    prompt: str | None = Field(default=None, min_length=1, max_length=1024)
    input_image_url: UrlField | None = None
    character_id: UUID | None = None
    animation_id: UUID | None = None
    runpod_job_id: Text255Field | None = None
    runpod_endpoint_id: Text255Field | None = None
    stage: str | None = Field(default=None, min_length=1, max_length=64)
    progress: int | None = Field(default=None, ge=0, le=100)
    duration_seconds: int | None = Field(default=None, ge=1, le=60)
    duration_ms: int | None = Field(default=None, ge=0)
    clip_name: ClipNameField | None = None
    is_loop: bool | None = None
    result: dict[str, Any] | None = None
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
    provider: GenerationProvider | None = None
    stage: str | None = None
    progress: int | None = Field(default=None, ge=0, le=100)
    duration_seconds: int | None = Field(default=None, ge=1)
    duration_ms: int | None = Field(default=None, ge=0)
    clip_name: str | None = Field(default=None, max_length=100)
    is_loop: bool | None = None
    result: dict[str, Any] | None = None
    seed: int | None = None
    error: str | None = Field(default=None, max_length=500)
    completed_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class GenerationProviderOptionSchema(ApiSchema):
    id: GenerationProvider
    label: str
    description: str | None = None
    cost_credits: int = Field(ge=0)


class GenerationDurationLimitsSchema(ApiSchema):
    min: int = Field(ge=1)
    max: int = Field(ge=1)
    default: int = Field(ge=1)


class GenerationOptionsSchema(ApiSchema):
    character_providers: list[GenerationProviderOptionSchema]
    animation_cost_credits: int = Field(ge=0)
    animation_duration_seconds: GenerationDurationLimitsSchema
    max_prompt_length: int = Field(ge=1)
    max_clip_name_length: int = Field(ge=1)
