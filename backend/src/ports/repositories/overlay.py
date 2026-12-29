from abc import abstractmethod
from uuid import UUID

from domain.entities import Overlay
from ports.repositories.crud import CrudRepositoryInterface


class OverlayRepositoryInterface(CrudRepositoryInterface[Overlay]):
    @abstractmethod
    async def find_by_token(self, token: str) -> Overlay | None: ...

    @abstractmethod
    async def find_by_id_for_user(
        self, overlay_id: UUID, user_id: UUID
    ) -> Overlay | None: ...

    @abstractmethod
    async def list_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Overlay]: ...
