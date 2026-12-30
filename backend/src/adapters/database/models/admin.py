from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from sqlalchemy import UUID, CheckConstraint, ForeignKey, func, text
from sqlalchemy.orm import Mapped, mapped_column, relationship, validates

from adapters.database.models import Base, TimestampMixin
from adapters.database.types import (
    INTEGER_PRIMARY_KEY,
    STRING_64,
    STRING_100,
    STRING_255,
    TIMESTAMPTZ,
    UUID_PRIMARY_KEY,
)
from adapters.passwords import PasswordSecurity
from domain.entities import Admin, AdminRefreshToken
from domain.security import TokenManager
from domain.validators import AuthValidator, TextValidator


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

    @classmethod
    def create(
        cls, username: str, raw_password: str, is_owner: bool = False
    ) -> AdminModel:
        admin = cls(username=username, is_owner=is_owner)
        admin.password = raw_password
        return admin

    @validates("username")
    def validate_username(self, key: str, value: str) -> str:
        return TextValidator.validate_username(value, field_username="Username") or ""

    @validates("hashed_password")
    def validate_hashed_password(self, key: str, value: str) -> str:
        return (
            TextValidator.validate_text(key, value, min_length=1, max_length=255) or ""
        )

    @property
    def password(self) -> None:
        raise AttributeError(
            "Password is write-only. Use the setter to set the password."
        )

    @password.setter
    def password(self, raw_password: str) -> None:
        AuthValidator.validate_password_strength(raw_password)
        self.hashed_password = PasswordSecurity.hash_password(raw_password)

    def verify_password(self, raw_password: str) -> bool:
        return PasswordSecurity.verify_password(raw_password, self.hashed_password)

    def needs_rehash(self) -> bool:
        return PasswordSecurity.needs_rehash(self.hashed_password)

    def verify_and_maybe_rehash(self, raw_password: str) -> bool:
        is_valid = PasswordSecurity.verify_password(raw_password, self.hashed_password)
        if is_valid and PasswordSecurity.needs_rehash(self.hashed_password):
            self.hashed_password = PasswordSecurity.hash_password(raw_password)
        return is_valid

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
        model = cls(username=admin.username or "", is_owner=admin.is_owner)
        if admin.password:
            model.password = admin.password
        elif admin.hashed_password:
            model.hashed_password = admin.hashed_password
        if admin.id is not None:
            model.id = admin.id
        if admin.created_at is not None:
            model.created_at = admin.created_at
        if admin.updated_at is not None:
            model.updated_at = admin.updated_at
        return model


class AdminTokenBaseModel(Base):
    __abstract__ = True

    id: Mapped[INTEGER_PRIMARY_KEY]
    hashed_token: Mapped[STRING_64] = mapped_column(unique=True, index=True)
    expires_at: Mapped[TIMESTAMPTZ] = mapped_column(index=True)
    created_at: Mapped[TIMESTAMPTZ] = mapped_column(server_default=func.now())
    admin_id: Mapped[uuid.UUID] = mapped_column(
        UUID, ForeignKey("admins.id", ondelete="CASCADE"), index=True
    )

    @validates("hashed_token")
    def validate_hashed_token(self, key: str, value: str) -> str:
        return (
            TextValidator.validate_text(key, value, min_length=64, max_length=64) or ""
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
