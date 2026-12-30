from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, select, update
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import OverlayActionModel
from adapters.database.repositories import CrudRepository
from domain.entities import OverlayAction
from domain.enums import OverlayActionStatus
from domain.exceptions import DatabaseError
from ports.repositories import OverlayActionRepositoryInterface


class OverlayActionRepository(
    CrudRepository[OverlayActionModel, OverlayAction],
    OverlayActionRepositoryInterface,
):
    model_class = OverlayActionModel
    entity_class = OverlayAction

    async def expire_overdue(
        self,
        now: datetime,
        *,
        overlay_id: UUID | None = None,
        limit: int = 1000,
    ) -> int:
        try:
            ids = (
                select(OverlayActionModel.id)
                .where(
                    OverlayActionModel.status == OverlayActionStatus.QUEUED,
                    OverlayActionModel.expires_at.is_not(None),
                    OverlayActionModel.expires_at <= now,
                )
                .limit(limit)
            )
            if overlay_id is not None:
                ids = ids.where(OverlayActionModel.overlay_id == overlay_id)
            result = await self.db.execute(
                update(OverlayActionModel)
                .where(OverlayActionModel.id.in_(ids))
                .values(status=OverlayActionStatus.EXPIRED)
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0)
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to expire overdue overlay actions", cause=e
            ) from e

    async def get_next_queued(
        self, overlay_id: UUID, now: datetime
    ) -> OverlayAction | None:
        try:
            model = await self.db.scalar(
                select(OverlayActionModel)
                .where(
                    OverlayActionModel.overlay_id == overlay_id,
                    OverlayActionModel.status == OverlayActionStatus.QUEUED,
                    (
                        OverlayActionModel.expires_at.is_(None)
                        | (OverlayActionModel.expires_at > now)
                    ),
                )
                .order_by(
                    OverlayActionModel.priority.desc(),
                    OverlayActionModel.created_at.asc(),
                    OverlayActionModel.id.asc(),
                )
                .limit(1)
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to get next overlay action", cause=e) from e

    async def mark_played(
        self, action_id: UUID, overlay_id: UUID, played_at: datetime
    ) -> bool:
        try:
            result = await self.db.execute(
                update(OverlayActionModel)
                .where(
                    OverlayActionModel.id == action_id,
                    OverlayActionModel.overlay_id == overlay_id,
                    OverlayActionModel.status == OverlayActionStatus.QUEUED,
                )
                .values(
                    status=OverlayActionStatus.PLAYED,
                    played_at=played_at,
                )
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0) == 1
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to mark overlay action played", cause=e) from e

    async def delete_terminal_before(
        self, cutoff: datetime, *, limit: int = 1000
    ) -> int:
        try:
            terminal = (
                OverlayActionStatus.PLAYED,
                OverlayActionStatus.EXPIRED,
                OverlayActionStatus.FAILED,
            )
            batch = (
                select(OverlayActionModel.id)
                .where(
                    OverlayActionModel.status.in_(terminal),
                    OverlayActionModel.created_at < cutoff,
                )
                .limit(limit)
            )
            result = await self.db.execute(
                delete(OverlayActionModel)
                .where(OverlayActionModel.id.in_(batch))
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0)
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to delete old overlay actions", cause=e) from e
