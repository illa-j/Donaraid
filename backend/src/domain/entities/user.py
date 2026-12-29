from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass
class TelegramUserData:
    telegram_id: int
    first_name: str
    username: str | None = None
    last_name: str | None = None
    language_code: str | None = None
    photo_url: str | None = None


@dataclass
class GoogleAccountData:
    sub: str
    email: str | None = None
    email_verified: bool = False
    name: str | None = None
    given_name: str | None = None
    family_name: str | None = None
    picture: str | None = None


@dataclass
class User:
    id: UUID
    first_name: str
    telegram_id: int | None = None
    google_sub: str | None = None
    google_email: str | None = None
    username: str | None = None
    last_name: str | None = None
    language_code: str | None = None
    photo_url: str | None = None
    is_blocked: bool = False
    last_active_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @property
    def has_telegram(self) -> bool:
        return self.telegram_id is not None

    @property
    def has_google(self) -> bool:
        return self.google_sub is not None
