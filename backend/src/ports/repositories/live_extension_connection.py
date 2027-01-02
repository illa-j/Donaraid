from abc import abstractmethod
from uuid import UUID

from domain.entities import LiveExtensionConnection
from ports.repositories import UserOwnedRepositoryInterface


class LiveExtensionConnectionRepositoryInterface(
    UserOwnedRepositoryInterface[LiveExtensionConnection]
):
    @abstractmethod
    async def find_by_token_hash(
        self, token_hash: str
    ) -> LiveExtensionConnection | None: ...

    @abstractmethod
    async def list_active_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[LiveExtensionConnection]: ...
