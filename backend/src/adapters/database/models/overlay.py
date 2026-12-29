import secrets
import uuid
from typing import TYPE_CHECKING

from sqlalchemy import UUID, CheckConstraint, ForeignKey, text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models.base import Base, TimestampMixin
from adapters.database.types import STRING_64, UUID_PRIMARY_KEY
from domain.entities import Overlay
from domain.validators import TextValidator

if TYPE_CHECKING:
    from adapters.database.models.character import CharacterModel
    from adapters.database.models.stream_session import StreamSessionModel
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

    token: Mapped[STRING_64] = mapped_column(
        unique=True,
        index=True,
        default=lambda: secrets.token_urlsafe(32),
    )
    is_active: Mapped[bool] = mapped_column(
        default=True,
        server_default=text("true"),
        index=True,
    )

    sessions: Mapped[list[StreamSessionModel]] = relationship(
        "StreamSessionModel",
        back_populates="overlay",
        cascade="all, delete-orphan",
    )

    @validates("token")
    def validate_token(self, key: str, value: str) -> str:
        return (
            TextValidator.validate_text(key, value, min_length=32, max_length=64) or ""
        )

    def to_entity(self) -> Overlay:
        return Overlay(
            id=self.id,
            user_id=self.user_id,
            character_id=self.character_id,
            token=self.token,
            is_active=self.is_active,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, overlay: Overlay) -> "OverlayModel":
        return cls(
            id=overlay.id,
            user_id=overlay.user_id,
            character_id=overlay.character_id,
            token=overlay.token,
            is_active=overlay.is_active,
            created_at=overlay.created_at,
            updated_at=overlay.updated_at,
        )
