from datetime import datetime
from uuid import UUID

from sqlalchemy import delete, func, select, update
from sqlalchemy.exc import IntegrityError, SQLAlchemyError

from adapters.database.models import LiveEventModel, OverlayModel
from adapters.database.repositories import CrudRepository
from adapters.database.repositories.errors import is_unique_violation
from domain.entities import LiveEvent
from domain.enums import LiveEventStatus, LiveEventType
from domain.exceptions import DatabaseError, DuplicateLiveEventError
from ports.repositories import LiveEventRepositoryInterface


class LiveEventRepository(
    CrudRepository[LiveEventModel, LiveEvent], LiveEventRepositoryInterface
):
    model_class = LiveEventModel
    entity_class = LiveEvent

    async def create(self, instance: LiveEvent) -> LiveEvent:
        try:
            return await super().create(instance)
        except DatabaseError as exc:
            if isinstance(exc.cause, IntegrityError) and is_unique_violation(exc.cause):
                raise DuplicateLiveEventError() from exc
            raise

    async def find_by_external_event_id(
        self, overlay_id: UUID, external_event_id: str
    ) -> LiveEvent | None:
        try:
            model = await self.db.scalar(
                select(LiveEventModel).where(
                    LiveEventModel.overlay_id == overlay_id,
                    LiveEventModel.external_event_id == external_event_id,
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find live event", cause=e) from e

    async def list_by_overlay(
        self,
        overlay_id: UUID,
        skip: int = 0,
        limit: int = 100,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> list[LiveEvent]:
        try:
            statement = select(LiveEventModel).where(
                LiveEventModel.overlay_id == overlay_id
            )
            if status is not None:
                statement = statement.where(LiveEventModel.status == status)
            if event_type is not None:
                statement = statement.where(LiveEventModel.event_type == event_type)
            statement = (
                statement.order_by(
                    LiveEventModel.occurred_at.desc(),
                    LiveEventModel.id.desc(),
                )
                .offset(skip)
                .limit(limit)
            )
            result = await self.db.scalars(statement)
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list overlay live events", cause=e) from e

    def _user_statement(
        self,
        user_id: UUID,
        *,
        overlay_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ):
        statement = (
            select(LiveEventModel)
            .join(OverlayModel, LiveEventModel.overlay_id == OverlayModel.id)
            .where(OverlayModel.user_id == user_id)
        )
        if overlay_id is not None:
            statement = statement.where(LiveEventModel.overlay_id == overlay_id)
        if status is not None:
            statement = statement.where(LiveEventModel.status == status)
        if event_type is not None:
            statement = statement.where(LiveEventModel.event_type == event_type)
        return statement

    async def list_by_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        overlay_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> list[LiveEvent]:
        try:
            result = await self.db.scalars(
                self._user_statement(
                    user_id,
                    overlay_id=overlay_id,
                    status=status,
                    event_type=event_type,
                )
                .order_by(
                    LiveEventModel.occurred_at.desc(),
                    LiveEventModel.id.desc(),
                )
                .offset(skip)
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list user live events", cause=e) from e

    async def count_by_user(
        self,
        user_id: UUID,
        overlay_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> int:
        try:
            base = self._user_statement(
                user_id,
                overlay_id=overlay_id,
                status=status,
                event_type=event_type,
            ).with_only_columns(func.count(LiveEventModel.id))
            count = await self.db.scalar(base.select_from(LiveEventModel))
            return int(count or 0)
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to count user live events", cause=e) from e

    async def find_by_id_for_user(
        self, event_id: UUID, user_id: UUID
    ) -> LiveEvent | None:
        try:
            model = await self.db.scalar(
                select(LiveEventModel)
                .join(OverlayModel, LiveEventModel.overlay_id == OverlayModel.id)
                .where(
                    LiveEventModel.id == event_id,
                    OverlayModel.user_id == user_id,
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find user live event", cause=e) from e

    async def transition_status(
        self,
        event_id: UUID,
        *,
        allowed_from: tuple[LiveEventStatus, ...],
        to_status: LiveEventStatus,
        processed_at: datetime | None = None,
    ) -> bool:
        try:
            fields: dict[str, object] = {"status": to_status}
            if processed_at is not None:
                fields["processed_at"] = processed_at
            result = await self.db.execute(
                update(LiveEventModel)
                .where(
                    LiveEventModel.id == event_id,
                    LiveEventModel.status.in_(allowed_from),
                )
                .values(**fields)
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0) == 1
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to transition live event status", cause=e
            ) from e

    async def delete_older_than(self, cutoff: datetime, *, limit: int = 1000) -> int:
        try:
            batch = (
                select(LiveEventModel.id)
                .where(LiveEventModel.occurred_at < cutoff)
                .limit(limit)
            )
            result = await self.db.execute(
                delete(LiveEventModel)
                .where(LiveEventModel.id.in_(batch))
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0)
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to purge old live events", cause=e) from e
