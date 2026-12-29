import uuid
from typing import TYPE_CHECKING

from sqlalchemy import (
    UUID,
    CheckConstraint,
    Column,
    ForeignKey,
    Index,
    Table,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models.base import Base, TimestampMixin
from adapters.database.types import STRING_100, STRING_500, UUID_PRIMARY_KEY
from domain.entities import Collection
from domain.validators import TextValidator

if TYPE_CHECKING:
    from adapters.database.models.character import CharacterModel
    from adapters.database.models.user import UserModel


collection_characters = Table(
    "collection_characters",
    Base.metadata,
    Column(
        "collection_id",
        UUID,
        ForeignKey("collections.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Column(
        "character_id",
        UUID,
        ForeignKey("characters.id", ondelete="CASCADE"),
        primary_key=True,
    ),
    Index("ix_collection_characters_character_id", "character_id"),
)


class CollectionModel(TimestampMixin, Base):
    __tablename__ = "collections"
    __table_args__ = (
        Index("ix_collections_user_public", "user_id", "is_public"),
        CheckConstraint(
            "length(name) >= 1 AND length(name) <= 100",
            name="ck_collections_name_length",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )
    user: Mapped[UserModel] = relationship("UserModel", back_populates="collections")

    name: Mapped[STRING_100]
    description: Mapped[STRING_500 | None] = mapped_column(nullable=True)
    is_public: Mapped[bool] = mapped_column(
        default=False,
        server_default=text("false"),
        index=True,
    )

    characters: Mapped[list[CharacterModel]] = relationship(
        "CharacterModel",
        secondary=collection_characters,
        back_populates="collections",
    )

    @validates("name")
    def validate_name(self, key: str, value: str) -> str:
        return TextValidator.validate_text(key, value, min_length=1, max_length=100) or ""

    @validates("description")
    def validate_description(self, key: str, value: str | None) -> str | None:
        return TextValidator.validate_text(
            key, value, max_length=500, allow_none=True
        )

    def to_entity(self) -> Collection:
        return Collection(
            id=self.id,
            user_id=self.user_id,
            name=self.name,
            description=self.description,
            is_public=self.is_public,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, collection: Collection) -> "CollectionModel":
        return cls(
            id=collection.id,
            user_id=collection.user_id,
            name=collection.name,
            description=collection.description,
            is_public=collection.is_public,
            created_at=collection.created_at,
            updated_at=collection.updated_at,
        )
