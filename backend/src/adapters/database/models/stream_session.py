import uuid
from typing import TYPE_CHECKING

from sqlalchemy import UUID, CheckConstraint, ForeignKey, Index
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models.base import Base, TimestampMixin
from adapters.database.types import (
    LIVE_PLATFORM,
    STREAM_STATUS,
    STRING_255,
    TIMESTAMPTZ,
    UUID_PRIMARY_KEY,
)
from domain.entities import StreamSession
from domain.enums import LivePlatform, StreamStatus
from domain.validators import TextValidator

if TYPE_CHECKING:
    from adapters.database.models.character import CharacterModel
    from adapters.database.models.live_channel import LiveChannelModel
    from adapters.database.models.live_event import LiveEventModel
    from adapters.database.models.overlay import OverlayModel
    from adapters.database.models.user import UserModel


class StreamSessionModel(TimestampMixin, Base):
    __tablename__ = "stream_sessions"
    __table_args__ = (
        Index("ix_stream_sessions_user_status", "user_id", "status"),
        CheckConstraint(
            "ended_at IS NULL OR started_at IS NULL OR ended_at >= started_at",
            name="ck_stream_sessions_ended_after_started",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    user: Mapped[UserModel] = relationship(
        "UserModel", back_populates="stream_sessions"
    )

    channel_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("live_channels.id", ondelete="CASCADE"), index=True
    )
    channel: Mapped[LiveChannelModel] = relationship(
        "LiveChannelModel", back_populates="sessions"
    )

    overlay_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("overlays.id", ondelete="CASCADE"), index=True
    )
    overlay: Mapped[OverlayModel] = relationship(
        "OverlayModel", back_populates="sessions"
    )

    character_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("characters.id", ondelete="CASCADE"), index=True
    )
    character: Mapped[CharacterModel] = relationship(
        "CharacterModel", back_populates="stream_sessions"
    )

    platform: Mapped[LivePlatform] = mapped_column(LIVE_PLATFORM)
    external_stream_id: Mapped[STRING_255 | None] = mapped_column(nullable=True)
    title: Mapped[STRING_255 | None] = mapped_column(nullable=True)
    status: Mapped[StreamStatus] = mapped_column(
        STREAM_STATUS,
        default=StreamStatus.SCHEDULED,
        server_default=StreamStatus.SCHEDULED.value,
    )
    started_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)
    ended_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)

    events: Mapped[list[LiveEventModel]] = relationship(
        "LiveEventModel",
        back_populates="session",
        cascade="all, delete-orphan",
    )

    @validates("external_stream_id", "title")
    def validate_optional_text(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, min_length=1, max_length=255, allow_none=True
        )

    def to_entity(self) -> StreamSession:
        return StreamSession(
            id=self.id,
            user_id=self.user_id,
            channel_id=self.channel_id,
            overlay_id=self.overlay_id,
            character_id=self.character_id,
            platform=self.platform,
            status=self.status,
            external_stream_id=self.external_stream_id,
            title=self.title,
            started_at=self.started_at,
            ended_at=self.ended_at,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, session: StreamSession) -> "StreamSessionModel":
        return cls(
            id=session.id,
            user_id=session.user_id,
            channel_id=session.channel_id,
            overlay_id=session.overlay_id,
            character_id=session.character_id,
            platform=session.platform,
            status=session.status,
            external_stream_id=session.external_stream_id,
            title=session.title,
            started_at=session.started_at,
            ended_at=session.ended_at,
            created_at=session.created_at,
            updated_at=session.updated_at,
        )
