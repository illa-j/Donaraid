from datetime import UTC, datetime
from uuid import UUID

from domain.entities import OverlayAction
from ports.repositories import OverlayActionRepositoryInterface, UnitOfWorkInterface
from ports.services import OverlayActionServiceInterface


class OverlayActionService(OverlayActionServiceInterface):
    def __init__(
        self,
        repository: OverlayActionRepositoryInterface,
        uow: UnitOfWorkInterface,
    ) -> None:
        self.repository = repository
        self.uow = uow

    async def next_action(self, overlay_id: UUID) -> OverlayAction | None:
        now = datetime.now(UTC)
        try:
            expired = await self.repository.expire_overdue(now, overlay_id=overlay_id)
            action = await self.repository.get_next_queued(overlay_id, now)
            if expired:
                await self.uow.commit()
            return action
        except Exception:
            await self.uow.rollback()
            raise

    async def acknowledge(self, overlay_id: UUID, action_id: UUID) -> bool:
        try:
            played = await self.repository.mark_played(
                action_id, overlay_id, datetime.now(UTC)
            )
            await self.uow.commit()
            return played
        except Exception:
            await self.uow.rollback()
            raise
