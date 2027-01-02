import re
import uuid

from sqlalchemy import UUID, CheckConstraint, ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, validates

from adapters.database.models import Base, TimestampMixin
from adapters.database.types import (
    STRING_64,
    STRING_255,
    TIMESTAMPTZ,
    UUID_PRIMARY_KEY,
)
from domain.entities import LiveExtensionConnection
from domain.exceptions import TextValidationError
from domain.validators import TextValidator


class LiveExtensionConnectionModel(TimestampMixin, Base):
    __tablename__ = "live_extension_connections"
    __table_args__ = (
        CheckConstraint(
            "length(token_hash) = 64",
            name="ck_live_extension_connections_token_hash_length",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    overlay_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("overlays.id", ondelete="CASCADE"), index=True
    )
    token_hash: Mapped[STRING_64] = mapped_column(unique=True, index=True)
    name: Mapped[STRING_255 | None] = mapped_column(nullable=True)
    last_used_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)
    revoked_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)

    @validates("token_hash")
    def validate_token_hash(self, key: str, value: str) -> str:
        token_hash = (
            TextValidator.validate_text(key, value, min_length=64, max_length=64) or ""
        )
        if not re.fullmatch(r"[0-9a-f]{64}", token_hash):
            raise TextValidationError(
                "Token hash", "must be a lowercase SHA-256 hex digest."
            )
        return token_hash

    @validates("name")
    def validate_name(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, min_length=1, max_length=255, allow_none=True
        )

    def to_entity(self) -> LiveExtensionConnection:
        return LiveExtensionConnection(
            id=self.id,
            user_id=self.user_id,
            overlay_id=self.overlay_id,
            token_hash=self.token_hash,
            name=self.name,
            created_at=self.created_at,
            updated_at=self.updated_at,
            last_used_at=self.last_used_at,
            revoked_at=self.revoked_at,
        )

    @classmethod
    def from_entity(
        cls, connection: LiveExtensionConnection
    ) -> LiveExtensionConnectionModel:
        return cls(
            id=connection.id,
            user_id=connection.user_id,
            overlay_id=connection.overlay_id,
            token_hash=connection.token_hash,
            name=connection.name,
            created_at=connection.created_at,
            updated_at=connection.updated_at,
            last_used_at=connection.last_used_at,
            revoked_at=connection.revoked_at,
        )
