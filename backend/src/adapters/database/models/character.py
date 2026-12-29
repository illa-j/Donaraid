import uuid
from typing import TYPE_CHECKING

from sqlalchemy import UUID, CheckConstraint, ForeignKey, Index, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from adapters.database.models.base import Base, TimestampMixin
from adapters.database.types import (
    STRING_100,
    STRING_500,
    STRING_1024,
    UUID_PRIMARY_KEY,
)
from domain.entities import Character

if TYPE_CHECKING:
    from adapters.database.models.animation import AnimationModel
    from adapters.database.models.collection import CollectionModel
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

    def to_entity(self) -> Character:
        return Character(
            id=self.id,
            user_id=self.user_id,
            name=self.name,
            description=self.description,
            model_url=self.model_url,
            preview_url=self.preview_url,
            is_public=self.is_public,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, character: Character) -> "CharacterModel":
        return cls(
            id=character.id,
            user_id=character.user_id,
            name=character.name,
            description=character.description,
            model_url=character.model_url,
            preview_url=character.preview_url,
            is_public=character.is_public,
            created_at=character.created_at,
            updated_at=character.updated_at,
        )
