from abc import ABC, abstractmethod
from uuid import UUID


class OverlayActionNotifierInterface(ABC):
    @abstractmethod
    async def notify(self, overlay_id: UUID) -> None: ...
