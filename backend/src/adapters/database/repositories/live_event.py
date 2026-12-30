from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select, update
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import LiveEventModel, StreamSessionModel
from adapters.database.repositories.crud import CrudRepository
from domain.entities import LiveEvent
from domain.enums import LiveEventStatus, LiveEventType
from domain.exceptions import DatabaseError
from ports.repositories import LiveEventRepositoryInterface


class LiveEventRepository(
    CrudRepository[LiveEventModel, LiveEvent], LiveEventRepositoryInterface
):
    model_class = LiveEventModel
    entity_class = LiveEvent

    async def find_by_external_event_id(
        self, session_id: UUID, external_event_id: str
    ) -> LiveEvent | None:
        try:
            model = await self.db.scalar(
                select(LiveEventModel).where(
                    LiveEventModel.session_id == session_id,
                    LiveEventModel.external_event_id == external_event_id,
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find live event", cause=e) from e

    async def list_by_session(
        self,
        session_id: UUID,
        skip: int = 0,
        limit: int = 100,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> list[LiveEvent]:
        try:
            statement = select(LiveEventModel).where(
                LiveEventModel.session_id == session_id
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
            raise DatabaseError("Failed to list session live events", cause=e) from e

    def _user_statement(
        self,
        user_id: UUID,
        *,
        session_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ):
        statement = (
            select(LiveEventModel)
            .join(
                StreamSessionModel,
                LiveEventModel.session_id == StreamSessionModel.id,
            )
            .where(StreamSessionModel.user_id == user_id)
        )
        if session_id is not None:
            statement = statement.where(
                LiveEventModel.session_id == session_id
            )
        if status is not None:
            statement = statement.where(LiveEventModel.status == status)
        if event_type is not None:
            statement = statement.where(
                LiveEventModel.event_type == event_type
            )
        return statement

    async def list_by_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        session_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> list[LiveEvent]:
        try:
            result = await self.db.scalars(
                self._user_statement(
                    user_id,
                    session_id=session_id,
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
        session_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> int:
        try:
            base = self._user_statement(
                user_id,
                session_id=session_id,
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
                .join(
                    StreamSessionModel,
                    LiveEventModel.session_id == StreamSessionModel.id,
                )
                .where(
                    LiveEventModel.id == event_id,
                    StreamSessionModel.user_id == user_id,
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

    async def set_trigger(
        self, event_id: UUID, trigger_id: UUID | None
    ) -> bool:
        try:
            result = await self.db.execute(
                update(LiveEventModel)
                .where(LiveEventModel.id == event_id)
                .values(trigger_id=trigger_id)
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0) == 1
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to set live event trigger", cause=e) from e
