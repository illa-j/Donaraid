from abc import abstractmethod

from domain.entities import Overlay
from ports.repositories import UserOwnedRepositoryInterface


class OverlayRepositoryInterface(UserOwnedRepositoryInterface[Overlay]):
    @abstractmethod
    async def find_by_token(self, token: str) -> Overlay | None: ...
