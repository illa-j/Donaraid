from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from sqlalchemy import UUID, CheckConstraint, ForeignKey, Index, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from adapters.database.models.base import Base, TimestampMixin
from adapters.database.types import (
    BIGINT,
    INTEGER_PRIMARY_KEY,
    STRING_10,
    STRING_64,
    STRING_255,
    STRING_320,
    STRING_512,
    TIMESTAMPTZ,
    UUID_PRIMARY_KEY,
)
from domain.entities import User, UserRefreshToken
from domain.security import TokenManager

if TYPE_CHECKING:
    from adapters.database.models.character import CharacterModel
    from adapters.database.models.collection import CollectionModel
    from adapters.database.models.generation import GenerationModel
    from adapters.database.models.payment import PaymentModel
    from adapters.database.models.wallet import WalletModel


class UserModel(TimestampMixin, Base):
    __tablename__ = "users"
    __table_args__ = (
        Index("ix_users_stats_created", "created_at"),
        CheckConstraint(
            "telegram_id IS NOT NULL OR google_sub IS NOT NULL",
            name="ck_users_has_identity",
        ),
        CheckConstraint(
            "length(first_name) >= 1 AND length(first_name) <= 255",
            name="ck_users_first_name_length",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]

    telegram_id: Mapped[BIGINT | None] = mapped_column(
        unique=True, index=True, nullable=True
    )
    google_sub: Mapped[STRING_255 | None] = mapped_column(
        unique=True, index=True, nullable=True
    )
    google_email: Mapped[STRING_320 | None] = mapped_column(
        index=True, nullable=True
    )
    username: Mapped[STRING_255 | None] = mapped_column(nullable=True)
    first_name: Mapped[STRING_255] = mapped_column(index=True)
    last_name: Mapped[STRING_255 | None] = mapped_column(nullable=True)
    language_code: Mapped[STRING_10 | None] = mapped_column(nullable=True)
    photo_url: Mapped[STRING_512 | None] = mapped_column(nullable=True)

    is_blocked: Mapped[bool] = mapped_column(
        default=False,
        server_default=text("false"),
    )

    last_active_at: Mapped[TIMESTAMPTZ | None] = mapped_column(nullable=True)

    wallet: Mapped[WalletModel | None] = relationship(
        "WalletModel",
        back_populates="user",
        uselist=False,
        cascade="all, delete-orphan",
    )
    payments: Mapped[list[PaymentModel]] = relationship(
        "PaymentModel", back_populates="user"
    )
    generations: Mapped[list[GenerationModel]] = relationship(
        "GenerationModel",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    characters: Mapped[list[CharacterModel]] = relationship(
        "CharacterModel",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    collections: Mapped[list[CollectionModel]] = relationship(
        "CollectionModel",
        back_populates="user",
        cascade="all, delete-orphan",
    )
    refresh_tokens: Mapped[list[UserRefreshTokenModel]] = relationship(
        "UserRefreshTokenModel",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    def to_entity(self) -> User:
        return User(
            id=self.id,
            telegram_id=self.telegram_id,
            google_sub=self.google_sub,
            google_email=self.google_email,
            username=self.username,
            first_name=self.first_name,
            last_name=self.last_name,
            language_code=self.language_code,
            photo_url=self.photo_url,
            is_blocked=self.is_blocked,
            last_active_at=self.last_active_at,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, user: User) -> UserModel:
        return cls(
            id=user.id,
            telegram_id=user.telegram_id,
            google_sub=user.google_sub,
            google_email=user.google_email,
            username=user.username,
            first_name=user.first_name,
            last_name=user.last_name,
            language_code=user.language_code,
            photo_url=user.photo_url,
            is_blocked=user.is_blocked,
            last_active_at=user.last_active_at,
            created_at=user.created_at,
            updated_at=user.updated_at,
        )


class UserTokenBaseModel(Base):
    __abstract__ = True

    id: Mapped[INTEGER_PRIMARY_KEY]
    hashed_token: Mapped[STRING_64] = mapped_column(unique=True, index=True)
    expires_at: Mapped[TIMESTAMPTZ]
    created_at: Mapped[TIMESTAMPTZ] = mapped_column(
        server_default=func.now()
    )
    user_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("users.id", ondelete="CASCADE"), index=True
    )

    @property
    def token(self) -> str:
        raise AttributeError("Token is write-only. Use the setter to set the token.")

    @token.setter
    def token(self, value: str) -> None:
        self.hashed_token = TokenManager.hash_token(value)

    def verify_token(self, plain_token: str) -> bool:
        return TokenManager.verify_token(plain_token, self.hashed_token)


class UserRefreshTokenModel(UserTokenBaseModel):
    __tablename__ = "user_refresh_tokens"
    __table_args__ = (
        CheckConstraint(
            "length(hashed_token) = 64",
            name="ck_user_refresh_tokens_hashed_token_length",
        ),
        CheckConstraint(
            "expires_at > created_at",
            name="ck_user_refresh_tokens_expires_after_created",
        ),
    )

    user: Mapped[UserModel] = relationship("UserModel", back_populates="refresh_tokens")

    @classmethod
    def create(
        cls, user_id: uuid.UUID, days_valid: int, token: str
    ) -> UserRefreshTokenModel:
        expires_at = datetime.now(UTC) + timedelta(days=days_valid)
        instance = cls(user_id=user_id, expires_at=expires_at)
        instance.token = token
        return instance

    def __repr__(self) -> str:
        return f"<UserRefreshTokenModel(id={self.id}, expires_at={self.expires_at})>"

    def to_entity(self) -> UserRefreshToken:
        return UserRefreshToken(
            id=self.id,
            user_id=self.user_id,
            expires_at=self.expires_at,
        )
