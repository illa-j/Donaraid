from datetime import datetime, timedelta

from ports.repositories import (
    AdminRefreshTokenRepositoryInterface,
    LiveEventRepositoryInterface,
    OverlayActionRepositoryInterface,
    UnitOfWorkInterface,
    UserRefreshTokenRepositoryInterface,
)
from ports.services import MaintenanceServiceInterface


class MaintenanceService(MaintenanceServiceInterface):
    def __init__(
        self,
        user_refresh_token_repository: UserRefreshTokenRepositoryInterface,
        admin_refresh_token_repository: AdminRefreshTokenRepositoryInterface,
        overlay_action_repository: OverlayActionRepositoryInterface,
        live_event_repository: LiveEventRepositoryInterface,
        uow: UnitOfWorkInterface,
    ) -> None:
        self.user_refresh_token_repository = user_refresh_token_repository
        self.admin_refresh_token_repository = admin_refresh_token_repository
        self.overlay_action_repository = overlay_action_repository
        self.live_event_repository = live_event_repository
        self.uow = uow

    async def cleanup_refresh_tokens(
        self, before: datetime, *, batch_size: int = 1000
    ) -> int:
        total = 0
        try:
            while True:
                deleted = await self.user_refresh_token_repository.delete_expired(
                    before, limit=batch_size
                )
                deleted += await self.admin_refresh_token_repository.delete_expired(
                    before, limit=batch_size
                )
                await self.uow.commit()
                total += deleted
                if deleted < batch_size:
                    break
            return total
        except Exception:
            await self.uow.rollback()
            raise

    async def expire_and_cleanup_overlay_actions(
        self,
        now: datetime,
        *,
        retention_hours: int = 24,
        batch_size: int = 1000,
    ) -> tuple[int, int]:
        expired_total = 0
        deleted_total = 0
        try:
            while True:
                expired = await self.overlay_action_repository.expire_overdue(
                    now, limit=batch_size
                )
                await self.uow.commit()
                expired_total += expired
                if expired < batch_size:
                    break
            cutoff = now - timedelta(hours=retention_hours)
            while True:
                deleted = await self.overlay_action_repository.delete_terminal_before(
                    cutoff, limit=batch_size
                )
                await self.uow.commit()
                deleted_total += deleted
                if deleted < batch_size:
                    break
            return expired_total, deleted_total
        except Exception:
            await self.uow.rollback()
            raise

    async def purge_old_live_events(
        self, cutoff: datetime, *, batch_size: int = 1000
    ) -> int:
        total = 0
        try:
            while True:
                deleted = await self.live_event_repository.delete_older_than(
                    cutoff, limit=batch_size
                )
                await self.uow.commit()
                total += deleted
                if deleted < batch_size:
                    break
            return total
        except Exception:
            await self.uow.rollback()
            raise
