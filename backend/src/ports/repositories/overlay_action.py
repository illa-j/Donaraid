from abc import abstractmethod
from datetime import datetime
from uuid import UUID

from domain.entities import OverlayAction
from ports.repositories import CrudRepositoryInterface


class OverlayActionRepositoryInterface(CrudRepositoryInterface[OverlayAction]):
    @abstractmethod
    async def expire_overdue(
        self,
        now: datetime,
        *,
        overlay_id: UUID | None = None,
        limit: int = 1000,
    ) -> int: ...

    @abstractmethod
    async def get_next_queued(
        self, overlay_id: UUID, now: datetime
    ) -> OverlayAction | None: ...

    @abstractmethod
    async def mark_played(
        self, action_id: UUID, overlay_id: UUID, played_at: datetime
    ) -> bool: ...

    @abstractmethod
    async def delete_terminal_before(
        self, cutoff: datetime, *, limit: int = 1000
    ) -> int: ...
