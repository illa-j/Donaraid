import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    UUID,
    Boolean,
    CheckConstraint,
    Enum,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
    text,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models import Base, TimestampMixin
from adapters.database.types import (
    BIGINT,
    STRING_64,
    STRING_100,
    STRING_255,
    STRING_500,
    STRING_1024,
    TIMESTAMPTZ,
    UUID_PRIMARY_KEY,
)
from domain.constants.generation import ALL_PROVIDER_VALUES
from domain.entities import Generation
from domain.enums import GenerationStatus, GenerationType
from domain.exceptions import TextValidationError
from domain.validators import NumberValidator, TextValidator
from domain.validators.generation import validate_clip_name

if TYPE_CHECKING:
    from adapters.database.models.animation import AnimationModel
    from adapters.database.models.character import CharacterModel
    from adapters.database.models.user import UserModel


class GenerationModel(TimestampMixin, Base):
    """Character or animation generation job."""

    __tablename__ = "generations"
    __table_args__ = (
        Index("ix_generations_user_created", "user_id", "created_at"),
        CheckConstraint(
            "credits_spent >= 0",
            name="ck_generations_credits_spent_non_negative",
        ),
        CheckConstraint(
            "completed_at IS NULL OR completed_at >= created_at",
            name="ck_generations_completed_after_created",
        ),
        CheckConstraint(
            "input_image_url IS NULL OR length(input_image_url) > 0",
            name="ck_generations_input_image_url_not_empty",
        ),
        CheckConstraint(
            "provider IS NULL OR provider IN ('hunyuan', 'hymotion')",
            name="ck_generations_provider_valid",
        ),
        CheckConstraint(
            "progress IS NULL OR (progress >= 0 AND progress <= 100)",
            name="ck_generations_progress_range",
        ),
        CheckConstraint(
            "duration_seconds IS NULL OR duration_seconds > 0",
            name="ck_generations_duration_seconds_positive",
        ),
        CheckConstraint(
            "duration_ms IS NULL OR duration_ms >= 0",
            name="ck_generations_duration_ms_non_negative",
        ),
        CheckConstraint(
            "clip_name IS NULL OR length(clip_name) > 0",
            name="ck_generations_clip_name_not_empty",
        ),
        Index("ix_generations_status_created", "status", "created_at"),
        CheckConstraint(
            "idempotency_key IS NULL OR length(idempotency_key) > 0",
            name="ck_generations_idempotency_key_not_empty",
        ),
        UniqueConstraint(
            "user_id",
            "idempotency_key",
            name="uq_generations_user_idempotency_key",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    user: Mapped[UserModel] = relationship("UserModel", back_populates="generations")

    type: Mapped[GenerationType] = mapped_column(
        Enum(
            GenerationType,
            values_callable=lambda enum: [item.value for item in enum],
            name="generation_type",
        ),
    )
    status: Mapped[GenerationStatus] = mapped_column(
        Enum(
            GenerationStatus,
            values_callable=lambda enum: [item.value for item in enum],
            name="generation_status",
        ),
        default=GenerationStatus.PENDING,
        server_default=GenerationStatus.PENDING.value,
    )
    prompt: Mapped[STRING_1024 | None] = mapped_column(nullable=True)
    input_image_url: Mapped[STRING_1024 | None] = mapped_column(nullable=True)

    character_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID,
        ForeignKey("characters.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    character: Mapped[CharacterModel | None] = relationship("CharacterModel")
    animation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID,
        ForeignKey("animations.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    animation: Mapped[AnimationModel | None] = relationship("AnimationModel")

    credits_spent: Mapped[int] = mapped_column(default=0, server_default=text("0"))
    runpod_job_id: Mapped[STRING_255 | None] = mapped_column(
        unique=True, index=True, nullable=True
    )
    runpod_endpoint_id: Mapped[STRING_255 | None] = mapped_column(nullable=True)
    provider: Mapped[str | None] = mapped_column(String(32), nullable=True)
    stage: Mapped[STRING_64 | None] = mapped_column(nullable=True)
    progress: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    clip_name: Mapped[STRING_100 | None] = mapped_column(nullable=True)
    is_loop: Mapped[bool | None] = mapped_column(Boolean, nullable=True)
    result: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True)
    seed: Mapped[BIGINT | None] = mapped_column(nullable=True)
    error: Mapped[STRING_500 | None] = mapped_column(nullable=True)
    completed_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(128), nullable=True)

    @validates("prompt")
    def validate_prompt(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(key, value, max_length=1024, allow_none=True)

    @validates("input_image_url")
    def validate_input_image_url(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_url(
            value, field_name="Input image URL", max_length=1024, allow_none=True
        )

    @validates("credits_spent")
    def validate_credits_spent(self, key: str, value: int) -> int:
        return int(NumberValidator.validate_number(key, value, ge=0))

    @validates("runpod_job_id", "runpod_endpoint_id")
    def validate_runpod_text(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, min_length=1, max_length=255, allow_none=True
        )

    @validates("error")
    def validate_error(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(key, value, max_length=500, allow_none=True)

    @validates("provider")
    def validate_provider(self, key: str, value: str | None) -> str | None:
        if value is None:
            return None
        if value not in ALL_PROVIDER_VALUES:
            raise TextValidationError(key, "has an unsupported provider value.")
        return value

    @validates("stage")
    def validate_stage(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, min_length=1, max_length=64, allow_none=True
        )

    @validates("progress")
    def validate_progress(self, key: str, value: int | None) -> int | None:
        if value is None:
            return None
        return int(NumberValidator.validate_number(key, value, ge=0, le=100))

    @validates("duration_seconds")
    def validate_duration_seconds(self, key: str, value: int | None) -> int | None:
        if value is None:
            return None
        return int(NumberValidator.validate_number(key, value, ge=1, le=60))

    @validates("duration_ms")
    def validate_duration_ms(self, key: str, value: int | None) -> int | None:
        if value is None:
            return None
        return int(NumberValidator.validate_number(key, value, ge=0))

    @validates("clip_name")
    def validate_clip_name(self, key: str, value: str | None) -> str | None:
        return validate_clip_name(value, column=key)

    @validates("idempotency_key")
    def validate_idempotency_key(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, min_length=1, max_length=128, allow_none=True
        )

    def to_entity(self) -> Generation:
        return Generation(
            id=self.id,
            user_id=self.user_id,
            type=self.type,
            status=self.status,
            prompt=self.prompt,
            input_image_url=self.input_image_url,
            character_id=self.character_id,
            animation_id=self.animation_id,
            credits_spent=self.credits_spent,
            runpod_job_id=self.runpod_job_id,
            runpod_endpoint_id=self.runpod_endpoint_id,
            provider=self.provider,
            stage=self.stage,
            progress=self.progress,
            duration_seconds=self.duration_seconds,
            duration_ms=self.duration_ms,
            clip_name=self.clip_name,
            is_loop=self.is_loop,
            result=self.result,
            seed=self.seed,
            error=self.error,
            completed_at=self.completed_at,
            created_at=self.created_at,
            updated_at=self.updated_at,
            idempotency_key=self.idempotency_key,
        )

    @classmethod
    def from_entity(cls, generation: Generation) -> GenerationModel:
        return cls(
            id=generation.id,
            user_id=generation.user_id,
            type=generation.type,
            status=generation.status,
            prompt=generation.prompt,
            input_image_url=generation.input_image_url,
            character_id=generation.character_id,
            animation_id=generation.animation_id,
            credits_spent=generation.credits_spent,
            runpod_job_id=generation.runpod_job_id,
            runpod_endpoint_id=generation.runpod_endpoint_id,
            provider=generation.provider,
            stage=generation.stage,
            progress=generation.progress,
            duration_seconds=generation.duration_seconds,
            duration_ms=generation.duration_ms,
            clip_name=generation.clip_name,
            is_loop=generation.is_loop,
            result=generation.result,
            seed=generation.seed,
            error=generation.error,
            completed_at=generation.completed_at,
            created_at=generation.created_at,
            updated_at=generation.updated_at,
            idempotency_key=generation.idempotency_key,
        )
