import uuid
from typing import TYPE_CHECKING

from sqlalchemy import UUID, CheckConstraint, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models.base import Base, TimestampMixin
from adapters.database.types import (
    STRING_100,
    STRING_500,
    STRING_1024,
    UUID_PRIMARY_KEY,
)
from domain.entities import Animation
from domain.validators import NumberValidator, TextValidator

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

    @validates("name")
    def validate_name(self, key: str, value: str) -> str:
        return TextValidator.validate_text(key, value, min_length=1, max_length=100) or ""

    @validates("description")
    def validate_description(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, max_length=500, allow_none=True
        )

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

    def to_entity(self) -> Animation:
        return Animation(
            id=self.id,
            character_id=self.character_id,
            name=self.name,
            description=self.description,
            file_url=self.file_url,
            duration_ms=self.duration_ms,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, animation: Animation) -> "AnimationModel":
        return cls(
            id=animation.id,
            character_id=animation.character_id,
            name=animation.name,
            description=animation.description,
            file_url=animation.file_url,
            duration_ms=animation.duration_ms,
            created_at=animation.created_at,
            updated_at=animation.updated_at,
        )
