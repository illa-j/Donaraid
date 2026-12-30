from abc import abstractmethod

from domain.entities import Animation, Character, Overlay
from ports.services.owned import UserOwnedServiceInterface


class OverlayServiceInterface(UserOwnedServiceInterface[Overlay]):
    @abstractmethod
    async def get_public(
        self, token: str
    ) -> tuple[Overlay, Character, list[Animation]]: ...
