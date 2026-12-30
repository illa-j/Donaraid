from abc import ABC, abstractmethod
from uuid import UUID

from domain.entities import Animation, Character, Overlay, OverlayAction


class OverlaySocketBackendInterface(ABC):
    @abstractmethod
    async def load_public(
        self, token: str
    ) -> tuple[Overlay, Character, list[Animation]]: ...

    @abstractmethod
    async def next_action(self, overlay_id: UUID) -> OverlayAction | None: ...

    @abstractmethod
    async def acknowledge(self, overlay_id: UUID, action_id: UUID) -> bool: ...
