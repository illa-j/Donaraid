import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    UUID,
    CheckConstraint,
    ForeignKey,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models import Base, TimestampMixin
from adapters.database.types import (
    LIVE_EVENT_TYPE,
    LIVE_PLATFORM,
    STRING_100,
    STRING_500,
    UUID_PRIMARY_KEY,
)
from domain.entities import LiveTrigger, normalize_event_key
from domain.enums import LiveEventType, LivePlatform
from domain.validators import NumberValidator, TextValidator

if TYPE_CHECKING:
    from adapters.database.models.animation import AnimationModel
    from adapters.database.models.character import CharacterModel
    from adapters.database.models.user import UserModel


class LiveTriggerModel(TimestampMixin, Base):
    __tablename__ = "live_triggers"
    __table_args__ = (
        CheckConstraint(
            "length(event_key) > 0",
            name="ck_live_triggers_event_key_not_empty",
        ),
        CheckConstraint(
            "length(event_name) > 0",
            name="ck_live_triggers_event_name_not_empty",
        ),
        CheckConstraint(
            "queue_ttl_seconds >= 0",
            name="ck_live_triggers_queue_ttl_non_negative",
        ),
        CheckConstraint(
            "animation_id IS NOT NULL OR line IS NOT NULL",
            name="ck_live_triggers_action_present",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    user: Mapped[UserModel] = relationship("UserModel", back_populates="live_triggers")

    character_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("characters.id", ondelete="CASCADE"), index=True
    )
    character: Mapped[CharacterModel] = relationship(
        "CharacterModel", back_populates="live_triggers"
    )

    platform: Mapped[LivePlatform] = mapped_column(LIVE_PLATFORM)
    event_type: Mapped[LiveEventType] = mapped_column(LIVE_EVENT_TYPE)
    event_key: Mapped[STRING_100]
    event_name: Mapped[STRING_100]

    animation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID,
        ForeignKey("animations.id", ondelete="CASCADE"),
        index=True,
        nullable=True,
    )
    animation: Mapped[AnimationModel | None] = relationship(
        "AnimationModel", back_populates="live_triggers"
    )
    line: Mapped[STRING_500 | None] = mapped_column(nullable=True)
    queue_ttl_seconds: Mapped[int] = mapped_column(
        default=60,
        server_default=text("60"),
    )
    priority: Mapped[int] = mapped_column(
        default=0,
        server_default=text("0"),
    )
    is_enabled: Mapped[bool] = mapped_column(
        default=True,
        server_default=text("true"),
        index=True,
    )

    @validates("event_key")
    def validate_event_key(self, key: str, value: str) -> str:
        normalized = normalize_event_key(value)
        return (
            TextValidator.validate_text(key, normalized, min_length=1, max_length=100)
            or ""
        )

    @validates("event_name")
    def validate_event_name(self, key: str, value: str) -> str:
        return (
            TextValidator.validate_text(key, value, min_length=1, max_length=100) or ""
        )

    @validates("line")
    def validate_line(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, min_length=1, max_length=500, allow_none=True
        )

    @validates("queue_ttl_seconds")
    def validate_queue_ttl_seconds(self, key: str, value: int) -> int:
        return int(NumberValidator.validate_number(key, value, ge=0, le=2**31 - 1))

    @validates("priority")
    def validate_priority(self, key: str, value: int) -> int:
        return int(
            NumberValidator.validate_number(
                key,
                value,
                ge=-(2**31),
                le=2**31 - 1,
            )
        )

    def to_entity(self) -> LiveTrigger:
        return LiveTrigger(
            id=self.id,
            user_id=self.user_id,
            character_id=self.character_id,
            platform=self.platform,
            event_type=self.event_type,
            event_key=self.event_key,
            event_name=self.event_name,
            animation_id=self.animation_id,
            line=self.line,
            queue_ttl_seconds=self.queue_ttl_seconds,
            priority=self.priority,
            is_enabled=self.is_enabled,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, trigger: LiveTrigger) -> LiveTriggerModel:
        return cls(
            id=trigger.id,
            user_id=trigger.user_id,
            character_id=trigger.character_id,
            platform=trigger.platform,
            event_type=trigger.event_type,
            event_key=trigger.event_key,
            event_name=trigger.event_name,
            animation_id=trigger.animation_id,
            line=trigger.line,
            queue_ttl_seconds=trigger.queue_ttl_seconds,
            priority=trigger.priority,
            is_enabled=trigger.is_enabled,
            created_at=trigger.created_at,
            updated_at=trigger.updated_at,
        )
