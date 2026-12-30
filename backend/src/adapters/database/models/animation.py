import uuid
from typing import TYPE_CHECKING

from sqlalchemy import UUID, Boolean, CheckConstraint, ForeignKey, Index, text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models import Base, TimestampMixin
from adapters.database.types import (
    STRING_100,
    STRING_500,
    STRING_1024,
    UUID_PRIMARY_KEY,
)
from domain.entities import Animation
from domain.validators import NumberValidator, TextValidator
from domain.validators.generation import validate_clip_name

if TYPE_CHECKING:
    from adapters.database.models.character import CharacterModel
    from adapters.database.models.live_trigger import LiveTriggerModel


class AnimationModel(TimestampMixin, Base):
    __tablename__ = "animations"
    __table_args__ = (
        Index("ix_animations_character_created", "character_id", "created_at"),
        CheckConstraint(
            "length(name) >= 1 AND length(name) <= 100",
            name="ck_animations_name_length",
        ),
        CheckConstraint(
            "length(file_url) > 0",
            name="ck_animations_file_url_not_empty",
        ),
        CheckConstraint(
            "duration_ms IS NULL OR duration_ms >= 0",
            name="ck_animations_duration_non_negative",
        ),
        CheckConstraint(
            "clip_name IS NULL OR length(clip_name) > 0",
            name="ck_animations_clip_name_not_empty",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    character_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("characters.id", ondelete="CASCADE"), index=True
    )
    character: Mapped[CharacterModel] = relationship(
        "CharacterModel", back_populates="animations"
    )
    live_triggers: Mapped[list[LiveTriggerModel]] = relationship(
        "LiveTriggerModel", back_populates="animation"
    )

    name: Mapped[STRING_100]
    description: Mapped[STRING_500 | None] = mapped_column(nullable=True)
    file_url: Mapped[STRING_1024]
    duration_ms: Mapped[int | None] = mapped_column(nullable=True)
    clip_name: Mapped[STRING_100 | None] = mapped_column(nullable=True)
    is_loop: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
    )
    asset_meta: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True)

    @validates("name")
    def validate_name(self, key: str, value: str) -> str:
        return (
            TextValidator.validate_text(key, value, min_length=1, max_length=100) or ""
        )

    @validates("description")
    def validate_description(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(key, value, max_length=500, allow_none=True)

    @validates("file_url")
    def validate_file_url(self, key: str, value: str) -> str:
        return (
            TextValidator.validate_url(value, field_name="File URL", max_length=1024)
            or ""
        )

    @validates("duration_ms")
    def validate_duration_ms(self, key: str, value: int | None) -> int | None:
        if value is None:
            return None
        return int(NumberValidator.validate_number(key, value, ge=0))

    @validates("clip_name")
    def validate_clip_name(self, key: str, value: str | None) -> str | None:
        return validate_clip_name(value, column=key)

    def to_entity(self) -> Animation:
        return Animation(
            id=self.id,
            character_id=self.character_id,
            name=self.name,
            description=self.description,
            file_url=self.file_url,
            duration_ms=self.duration_ms,
            clip_name=self.clip_name,
            is_loop=self.is_loop,
            asset_meta=self.asset_meta,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, animation: Animation) -> AnimationModel:
        return cls(
            id=animation.id,
            character_id=animation.character_id,
            name=animation.name,
            description=animation.description,
            file_url=animation.file_url,
            duration_ms=animation.duration_ms,
            clip_name=animation.clip_name,
            is_loop=animation.is_loop,
            asset_meta=animation.asset_meta,
            created_at=animation.created_at,
            updated_at=animation.updated_at,
        )
