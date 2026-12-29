import uuid
from typing import TYPE_CHECKING

from sqlalchemy import UUID, CheckConstraint, Enum, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models.base import Base, TimestampMixin
from adapters.database.types import (
    BIGINT,
    STRING_255,
    STRING_500,
    STRING_1024,
    TIMESTAMPTZ,
    UUID_PRIMARY_KEY,
)
from domain.entities import Generation
from domain.enums import GenerationStatus, GenerationType
from domain.validators import NumberValidator, TextValidator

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
    seed: Mapped[BIGINT | None] = mapped_column(nullable=True)
    error: Mapped[STRING_500 | None] = mapped_column(nullable=True)
    completed_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)

    @validates("prompt")
    def validate_prompt(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, max_length=1024, allow_none=True
        )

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
        return TextValidator.validate_text(
            key, value, max_length=500, allow_none=True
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
            seed=self.seed,
            error=self.error,
            completed_at=self.completed_at,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, generation: Generation) -> "GenerationModel":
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
            seed=generation.seed,
            error=generation.error,
            completed_at=generation.completed_at,
            created_at=generation.created_at,
            updated_at=generation.updated_at,
        )
