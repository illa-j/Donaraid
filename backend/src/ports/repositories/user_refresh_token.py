from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from domain.entities import UserRefreshToken


class UserRefreshTokenRepositoryInterface(ABC):
    @abstractmethod
    async def save(
        self, user_id: UUID, token: str, days_valid: int
    ) -> UserRefreshToken: ...

    @abstractmethod
    async def find_by_token(self, token: str) -> UserRefreshToken | None: ...

    @abstractmethod
    async def delete_by_token(self, token: str) -> bool: ...

    @abstractmethod
    async def delete_by_user_id(self, user_id: UUID) -> bool: ...

    @abstractmethod
    async def delete_expired(self, before: datetime, *, limit: int = 1000) -> int: ...
