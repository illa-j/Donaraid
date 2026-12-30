import re
import secrets
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import UUID, CheckConstraint, ForeignKey, text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models import Base, TimestampMixin
from adapters.database.types import (
    STRING_64,
    TIMESTAMPTZ,
    UUID_PRIMARY_KEY,
)
from domain.entities import Overlay
from domain.exceptions import TextValidationError
from domain.validators import TextValidator

if TYPE_CHECKING:
    from adapters.database.models.character import CharacterModel
    from adapters.database.models.live_channel import LiveChannelModel
    from adapters.database.models.live_event import LiveEventModel
    from adapters.database.models.overlay_action import OverlayActionModel
    from adapters.database.models.user import UserModel


class OverlayModel(TimestampMixin, Base):
    __tablename__ = "overlays"
    __table_args__ = (
        CheckConstraint(
            "length(token) >= 32",
            name="ck_overlays_token_length",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    user: Mapped[UserModel] = relationship("UserModel", back_populates="overlays")

    character_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("characters.id", ondelete="CASCADE"), index=True
    )
    character: Mapped[CharacterModel] = relationship(
        "CharacterModel", back_populates="overlays"
    )

    channel_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("live_channels.id", ondelete="CASCADE"), index=True
    )
    channel: Mapped[LiveChannelModel] = relationship(
        "LiveChannelModel", back_populates="overlays"
    )

    token: Mapped[STRING_64] = mapped_column(
        unique=True,
        index=True,
        default=lambda: secrets.token_urlsafe(32),
    )
    ingest_token_hash: Mapped[STRING_64 | None] = mapped_column(
        unique=True,
        index=True,
        nullable=True,
    )
    ingest_token_created_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)
    ingest_token_last_used_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)
    is_active: Mapped[bool] = mapped_column(
        default=True,
        server_default=text("true"),
        index=True,
    )

    events: Mapped[list[LiveEventModel]] = relationship(
        "LiveEventModel",
        back_populates="overlay",
        cascade="all, delete-orphan",
    )
    actions: Mapped[list[OverlayActionModel]] = relationship(
        "OverlayActionModel",
        cascade="all, delete-orphan",
    )

    @validates("token")
    def validate_token(self, key: str, value: str) -> str:
        token = (
            TextValidator.validate_text(key, value, min_length=32, max_length=64) or ""
        )
        if not re.fullmatch(r"[A-Za-z0-9_-]{32,64}", token):
            raise TextValidationError("Token", "must contain only URL-safe characters.")
        return token

    @validates("ingest_token_hash")
    def validate_ingest_token_hash(self, key: str, value: str | None) -> str | None:
        token_hash = TextValidator.validate_text(
            key, value, min_length=64, max_length=64, allow_none=True
        )
        if token_hash is not None and not re.fullmatch(r"[0-9a-f]{64}", token_hash):
            raise TextValidationError(
                "Ingest token hash", "must be a lowercase SHA-256 hex digest."
            )
        return token_hash

    def to_entity(self) -> Overlay:
        return Overlay(
            id=self.id,
            user_id=self.user_id,
            character_id=self.character_id,
            channel_id=self.channel_id,
            token=self.token,
            ingest_token_hash=self.ingest_token_hash,
            ingest_token_created_at=self.ingest_token_created_at,
            ingest_token_last_used_at=self.ingest_token_last_used_at,
            is_active=self.is_active,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, overlay: Overlay) -> OverlayModel:
        return cls(
            id=overlay.id,
            user_id=overlay.user_id,
            character_id=overlay.character_id,
            channel_id=overlay.channel_id,
            token=overlay.token,
            ingest_token_hash=overlay.ingest_token_hash,
            ingest_token_created_at=overlay.ingest_token_created_at,
            ingest_token_last_used_at=overlay.ingest_token_last_used_at,
            is_active=overlay.is_active,
            created_at=overlay.created_at,
            updated_at=overlay.updated_at,
        )
