from abc import ABC, abstractmethod
from datetime import datetime


class MaintenanceServiceInterface(ABC):
    @abstractmethod
    async def cleanup_refresh_tokens(
        self, before: datetime, *, batch_size: int = 1000
    ) -> int: ...

    @abstractmethod
    async def expire_and_cleanup_overlay_actions(
        self,
        now: datetime,
        *,
        retention_hours: int = 24,
        batch_size: int = 1000,
    ) -> tuple[int, int]: ...

    @abstractmethod
    async def purge_old_live_events(
        self, cutoff: datetime, *, batch_size: int = 1000
    ) -> int: ...
