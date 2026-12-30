from abc import ABC, abstractmethod
from uuid import UUID

from domain.entities import OverlayAction


class OverlayActionServiceInterface(ABC):
    @abstractmethod
    async def next_action(self, overlay_id: UUID) -> OverlayAction | None: ...

    @abstractmethod
    async def acknowledge(self, overlay_id: UUID, action_id: UUID) -> bool: ...
