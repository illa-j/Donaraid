import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    UUID,
    CheckConstraint,
    ForeignKey,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models.base import Base, TimestampMixin
from adapters.database.types import (
    LIVE_PLATFORM,
    STRING_255,
    STRING_1024,
    TIMESTAMPTZ,
    UUID_PRIMARY_KEY,
)
from domain.entities import LiveChannel
from domain.enums import LivePlatform
from domain.validators import TextValidator

if TYPE_CHECKING:
    from adapters.database.models.stream_session import StreamSessionModel
    from adapters.database.models.user import UserModel


class LiveChannelModel(TimestampMixin, Base):
    __tablename__ = "live_channels"
    __table_args__ = (
        UniqueConstraint(
            "platform",
            "external_channel_id",
            name="uq_live_channels_platform_external",
        ),
        CheckConstraint(
            "length(external_channel_id) > 0",
            name="ck_live_channels_external_channel_id_not_empty",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    user: Mapped[UserModel] = relationship("UserModel", back_populates="live_channels")

    platform: Mapped[LivePlatform] = mapped_column(LIVE_PLATFORM)
    external_channel_id: Mapped[STRING_255]
    handle: Mapped[STRING_255 | None] = mapped_column(nullable=True)
    display_name: Mapped[STRING_255 | None] = mapped_column(nullable=True)
    avatar_url: Mapped[STRING_1024 | None] = mapped_column(nullable=True)
    is_active: Mapped[bool] = mapped_column(
        default=True,
        server_default=text("true"),
        index=True,
    )
    connected_at: Mapped[TIMESTAMPTZ] = mapped_column(server_default=func.now())

    sessions: Mapped[list[StreamSessionModel]] = relationship(
        "StreamSessionModel",
        back_populates="channel",
        cascade="all, delete-orphan",
    )

    @validates("external_channel_id")
    def validate_external_channel_id(self, key: str, value: str) -> str:
        return (
            TextValidator.validate_text(key, value, min_length=1, max_length=255) or ""
        )

    @validates("handle", "display_name")
    def validate_optional_text(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, min_length=1, max_length=255, allow_none=True
        )

    @validates("avatar_url")
    def validate_avatar_url(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_url(
            value, field_name="Avatar URL", max_length=1024, allow_none=True
        )

    def to_entity(self) -> LiveChannel:
        return LiveChannel(
            id=self.id,
            user_id=self.user_id,
            platform=self.platform,
            external_channel_id=self.external_channel_id,
            handle=self.handle,
            display_name=self.display_name,
            avatar_url=self.avatar_url,
            is_active=self.is_active,
            connected_at=self.connected_at,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, channel: LiveChannel) -> "LiveChannelModel":
        return cls(
            id=channel.id,
            user_id=channel.user_id,
            platform=channel.platform,
            external_channel_id=channel.external_channel_id,
            handle=channel.handle,
            display_name=channel.display_name,
            avatar_url=channel.avatar_url,
            is_active=channel.is_active,
            connected_at=channel.connected_at,
            created_at=channel.created_at,
            updated_at=channel.updated_at,
        )
