import uuid

from sqlalchemy import UUID, CheckConstraint, ForeignKey, Index, Integer, text
from sqlalchemy.orm import Mapped, mapped_column, validates

from adapters.database.models import Base, TimestampMixin
from adapters.database.types import (
    OVERLAY_ACTION_STATUS,
    STRING_500,
    TIMESTAMPTZ,
    UUID_PRIMARY_KEY,
)
from domain.entities import OverlayAction
from domain.enums import OverlayActionStatus
from domain.validators import NumberValidator, TextValidator


class OverlayActionModel(TimestampMixin, Base):
    __tablename__ = "overlay_actions"
    __table_args__ = (
        Index(
            "ix_overlay_actions_queue",
            "overlay_id",
            "status",
            "priority",
            "created_at",
        ),
        Index("ix_overlay_actions_status_expires", "status", "expires_at"),
        CheckConstraint(
            "expires_at IS NULL OR expires_at > created_at",
            name="ck_overlay_actions_expires_after_created",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    overlay_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("overlays.id", ondelete="CASCADE"), index=True
    )
    event_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID,
        ForeignKey("live_events.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    trigger_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID,
        ForeignKey("live_triggers.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    animation_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID,
        ForeignKey("animations.id", ondelete="SET NULL"),
        index=True,
        nullable=True,
    )
    line: Mapped[STRING_500 | None] = mapped_column(nullable=True)
    priority: Mapped[int] = mapped_column(
        Integer,
        default=0,
        server_default=text("0"),
    )
    status: Mapped[OverlayActionStatus] = mapped_column(
        OVERLAY_ACTION_STATUS,
        default=OverlayActionStatus.QUEUED,
        server_default=OverlayActionStatus.QUEUED.value,
    )
    expires_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)
    delivered_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)
    played_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)

    @validates("line")
    def validate_line(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, min_length=1, max_length=500, allow_none=True
        )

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

    def to_entity(self) -> OverlayAction:
        return OverlayAction(
            id=self.id,
            overlay_id=self.overlay_id,
            event_id=self.event_id,
            trigger_id=self.trigger_id,
            animation_id=self.animation_id,
            line=self.line,
            priority=self.priority,
            status=self.status,
            expires_at=self.expires_at,
            delivered_at=self.delivered_at,
            played_at=self.played_at,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, action: OverlayAction) -> OverlayActionModel:
        return cls(
            id=action.id,
            overlay_id=action.overlay_id,
            event_id=action.event_id,
            trigger_id=action.trigger_id,
            animation_id=action.animation_id,
            line=action.line,
            priority=action.priority,
            status=action.status,
            expires_at=action.expires_at,
            delivered_at=action.delivered_at,
            played_at=action.played_at,
            created_at=action.created_at,
            updated_at=action.updated_at,
        )
