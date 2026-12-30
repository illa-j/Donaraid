from abc import ABC, abstractmethod
from datetime import datetime
from uuid import UUID

from domain.entities import AdminRefreshToken


class AdminRefreshTokenRepositoryInterface(ABC):
    @abstractmethod
    async def save(
        self, admin_id: UUID, token: str, days_valid: int
    ) -> AdminRefreshToken: ...

    @abstractmethod
    async def find_by_token(self, token: str) -> AdminRefreshToken | None: ...

    @abstractmethod
    async def delete_by_token(self, token: str) -> bool: ...

    @abstractmethod
    async def delete_by_admin_id(self, admin_id: UUID) -> bool: ...

    @abstractmethod
    async def delete_expired(self, before: datetime, *, limit: int = 1000) -> int: ...
