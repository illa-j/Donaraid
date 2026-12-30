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
from domain.entities import Character
from domain.validators import TextValidator

if TYPE_CHECKING:
    from adapters.database.models.animation import AnimationModel
    from adapters.database.models.collection import CollectionModel
    from adapters.database.models.live_trigger import LiveTriggerModel
    from adapters.database.models.overlay import OverlayModel
    from adapters.database.models.user import UserModel


class CharacterModel(TimestampMixin, Base):
    __tablename__ = "characters"
    __table_args__ = (
        Index("ix_characters_user_public", "user_id", "is_public"),
        CheckConstraint(
            "length(name) >= 1 AND length(name) <= 100",
            name="ck_characters_name_length",
        ),
        CheckConstraint(
            "length(model_url) > 0",
            name="ck_characters_model_url_not_empty",
        ),
        CheckConstraint(
            "preview_url IS NULL OR length(preview_url) > 0",
            name="ck_characters_preview_url_not_empty",
        ),
        CheckConstraint(
            "rig_fbx_url IS NULL OR length(rig_fbx_url) > 0",
            name="ck_characters_rig_fbx_url_not_empty",
        ),
        CheckConstraint(
            "rigged_model_url IS NULL OR length(rigged_model_url) > 0",
            name="ck_characters_rigged_model_url_not_empty",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    user: Mapped[UserModel] = relationship("UserModel", back_populates="characters")

    name: Mapped[STRING_100]
    description: Mapped[STRING_500 | None] = mapped_column(nullable=True)
    model_url: Mapped[STRING_1024]
    preview_url: Mapped[STRING_1024 | None] = mapped_column(nullable=True)
    is_public: Mapped[bool] = mapped_column(
        default=False,
        server_default=text("false"),
        index=True,
    )
    rig_fbx_url: Mapped[STRING_1024 | None] = mapped_column(nullable=True)
    rigged_model_url: Mapped[STRING_1024 | None] = mapped_column(nullable=True)
    is_rigged: Mapped[bool] = mapped_column(
        Boolean,
        default=False,
        server_default=text("false"),
    )
    asset_meta: Mapped[dict[str, object] | None] = mapped_column(JSONB, nullable=True)

    animations: Mapped[list[AnimationModel]] = relationship(
        "AnimationModel",
        back_populates="character",
        cascade="all, delete-orphan",
    )
    collections: Mapped[list[CollectionModel]] = relationship(
        "CollectionModel",
        secondary="collection_characters",
        back_populates="characters",
    )
    overlays: Mapped[list[OverlayModel]] = relationship(
        "OverlayModel",
        back_populates="character",
        cascade="all, delete-orphan",
    )
    live_triggers: Mapped[list[LiveTriggerModel]] = relationship(
        "LiveTriggerModel",
        back_populates="character",
        cascade="all, delete-orphan",
    )

    @validates("name")
    def validate_name(self, key: str, value: str) -> str:
        return (
            TextValidator.validate_text(key, value, min_length=1, max_length=100) or ""
        )

    @validates("description")
    def validate_description(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(key, value, max_length=500, allow_none=True)

    @validates("model_url")
    def validate_model_url(self, key: str, value: str) -> str:
        return (
            TextValidator.validate_url(value, field_name="Model URL", max_length=1024)
            or ""
        )

    @validates("preview_url")
    def validate_preview_url(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_url(
            value, field_name="Preview URL", max_length=1024, allow_none=True
        )

    @validates("rig_fbx_url", "rigged_model_url")
    def validate_rig_url(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_url(
            value, field_name=key, max_length=1024, allow_none=True
        )

    def to_entity(self) -> Character:
        return Character(
            id=self.id,
            user_id=self.user_id,
            name=self.name,
            description=self.description,
            model_url=self.model_url,
            preview_url=self.preview_url,
            is_public=self.is_public,
            rig_fbx_url=self.rig_fbx_url,
            rigged_model_url=self.rigged_model_url,
            is_rigged=self.is_rigged,
            asset_meta=self.asset_meta,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, character: Character) -> CharacterModel:
        return cls(
            id=character.id,
            user_id=character.user_id,
            name=character.name,
            description=character.description,
            model_url=character.model_url,
            preview_url=character.preview_url,
            is_public=character.is_public,
            rig_fbx_url=character.rig_fbx_url,
            rigged_model_url=character.rigged_model_url,
            is_rigged=character.is_rigged,
            asset_meta=character.asset_meta,
            created_at=character.created_at,
            updated_at=character.updated_at,
        )
