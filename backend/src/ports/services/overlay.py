from abc import abstractmethod
from uuid import UUID

from domain.entities import Animation, Character, Overlay
from ports.services import UserOwnedServiceInterface


class OverlayServiceInterface(UserOwnedServiceInterface[Overlay]):
    @abstractmethod
    async def get_public(
        self, token: str
    ) -> tuple[Overlay, Character, list[Animation]]: ...

    @abstractmethod
    async def rotate_ingest_token(self, user_id: UUID, overlay_id: UUID) -> Overlay: ...
