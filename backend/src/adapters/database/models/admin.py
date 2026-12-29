from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import UUID, CheckConstraint, ForeignKey, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from adapters.database.models.base import Base, TimestampMixin
from adapters.database.types import (
    INTEGER_PRIMARY_KEY,
    STRING_64,
    STRING_100,
    STRING_255,
    TIMESTAMPTZ,
    UUID_PRIMARY_KEY,
)
from domain.entities import Admin, AdminRefreshToken
from domain.security import TokenManager


class AdminModel(TimestampMixin, Base):
    __tablename__ = "admins"
    __table_args__ = (
        CheckConstraint(
            "length(username) >= 2 AND length(username) <= 100",
            name="ck_admins_username_length",
        ),
        CheckConstraint(
            "length(hashed_password) > 0",
            name="ck_admins_hashed_password_not_empty",
        ),
    )

    id: Mapped[UUID_PRIMARY_KEY]
    username: Mapped[STRING_100] = mapped_column(unique=True, index=True)
    hashed_password: Mapped[STRING_255]
    is_owner: Mapped[bool] = mapped_column(
        default=False,
        server_default=text("false"),
    )

    refresh_tokens: Mapped[list[AdminRefreshTokenModel]] = relationship(
        "AdminRefreshTokenModel",
        back_populates="admin",
        cascade="all, delete-orphan",
    )

    def to_entity(self) -> Admin:
        return Admin(
            id=self.id,
            username=self.username,
            hashed_password=self.hashed_password,
            is_owner=self.is_owner,
            created_at=self.created_at,
            updated_at=self.updated_at,
        )

    @classmethod
    def from_entity(cls, admin: Admin) -> AdminModel:
        return cls(
            id=admin.id,
            username=admin.username,
            hashed_password=admin.hashed_password,
            is_owner=admin.is_owner,
            created_at=admin.created_at,
            updated_at=admin.updated_at,
        )


class AdminTokenBaseModel(Base):
    __abstract__ = True

    id: Mapped[INTEGER_PRIMARY_KEY]
    hashed_token: Mapped[STRING_64] = mapped_column(unique=True, index=True)
    expires_at: Mapped[TIMESTAMPTZ]
    created_at: Mapped[TIMESTAMPTZ] = mapped_column(
        server_default=func.now()
    )
    admin_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("admins.id", ondelete="CASCADE"), index=True
    )

    @property
    def token(self) -> str:
        raise AttributeError("Token is write-only. Use the setter to set the token.")

    @token.setter
    def token(self, value: str) -> None:
        self.hashed_token = TokenManager.hash_token(value)

    def verify_token(self, plain_token: str) -> bool:
        return TokenManager.verify_token(plain_token, self.hashed_token)


class AdminRefreshTokenModel(AdminTokenBaseModel):
    __tablename__ = "admin_refresh_tokens"
    __table_args__ = (
        CheckConstraint(
            "length(hashed_token) = 64",
            name="ck_admin_refresh_tokens_hashed_token_length",
        ),
        CheckConstraint(
            "expires_at > created_at",
            name="ck_admin_refresh_tokens_expires_after_created",
        ),
    )

    admin: Mapped[AdminModel] = relationship(
        "AdminModel", back_populates="refresh_tokens"
    )

    @classmethod
    def create(
        cls, admin_id: uuid.UUID, days_valid: int, token: str
    ) -> AdminRefreshTokenModel:
        expires_at = datetime.now(UTC) + timedelta(days=days_valid)
        instance = cls(admin_id=admin_id, expires_at=expires_at)
        instance.token = token
        return instance

    def __repr__(self) -> str:
        return f"<AdminRefreshTokenModel(id={self.id}, expires_at={self.expires_at})>"

    def to_entity(self) -> AdminRefreshToken:
        return AdminRefreshToken(
            id=self.id,
            admin_id=self.admin_id,
            expires_at=self.expires_at,
        )
