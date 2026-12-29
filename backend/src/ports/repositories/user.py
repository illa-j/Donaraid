from abc import abstractmethod
from datetime import datetime
from uuid import UUID

from domain.entities import User
from ports.repositories.crud import CrudRepositoryInterface


class UserRepositoryInterface(CrudRepositoryInterface[User]):
    @abstractmethod
    async def find_by_telegram_id(self, telegram_id: int) -> User | None: ...

    @abstractmethod
    async def find_by_google_sub(self, google_sub: str) -> User | None: ...

    @abstractmethod
    async def find_by_google_email(self, google_email: str) -> User | None: ...

    @abstractmethod
    async def find_by_ids(self, user_ids: set[UUID]) -> list[User]: ...

    @abstractmethod
    async def update_last_active(
        self, user_id: UUID, when: datetime | None = None
    ) -> bool: ...

    @abstractmethod
    async def set_blocked(
        self, user_id: UUID, is_blocked: bool
    ) -> User | None: ...
