from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import StreamSessionModel
from adapters.database.repositories.crud import CrudRepository
from domain.entities import StreamSession
from domain.enums import LivePlatform, StreamStatus
from domain.exceptions import DatabaseError
from ports.repositories import StreamSessionRepositoryInterface


class StreamSessionRepository(
    CrudRepository[StreamSessionModel, StreamSession],
    StreamSessionRepositoryInterface,
):
    model_class = StreamSessionModel
    entity_class = StreamSession

    async def list_by_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        status: StreamStatus | None = None,
    ) -> list[StreamSession]:
        try:
            statement = select(StreamSessionModel).where(
                StreamSessionModel.user_id == user_id
            )
            if status is not None:
                statement = statement.where(StreamSessionModel.status == status)
            statement = (
                statement.order_by(StreamSessionModel.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            result = await self.db.scalars(statement)
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list stream sessions", cause=e) from e

    async def find_by_id_for_user(
        self, session_id: UUID, user_id: UUID
    ) -> StreamSession | None:
        try:
            model = await self.db.scalar(
                select(StreamSessionModel).where(
                    StreamSessionModel.id == session_id,
                    StreamSessionModel.user_id == user_id,
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to find user stream session", cause=e
            ) from e

    async def count_by_user(self, user_id: UUID) -> int:
        try:
            count = await self.db.scalar(
                select(func.count())
                .select_from(StreamSessionModel)
                .where(StreamSessionModel.user_id == user_id)
            )
            return int(count or 0)
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to count stream sessions", cause=e) from e

    async def find_active_for_overlay(
        self, overlay_id: UUID
    ) -> StreamSession | None:
        try:
            model = await self.db.scalar(
                select(StreamSessionModel)
                .where(
                    StreamSessionModel.overlay_id == overlay_id,
                    StreamSessionModel.status == StreamStatus.LIVE,
                )
                .order_by(StreamSessionModel.started_at.desc())
                .limit(1)
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find active overlay session", cause=e) from e

    async def find_by_external_stream_id(
        self, platform: LivePlatform, external_stream_id: str
    ) -> StreamSession | None:
        try:
            model = await self.db.scalar(
                select(StreamSessionModel).where(
                    StreamSessionModel.platform == platform,
                    StreamSessionModel.external_stream_id == external_stream_id,
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to find stream session by external id", cause=e
            ) from e

    async def update_status(
        self,
        session_id: UUID,
        status: StreamStatus,
        *,
        started_at: datetime | None = None,
        ended_at: datetime | None = None,
    ) -> StreamSession | None:
        try:
            model = await self.db.scalar(
                select(StreamSessionModel)
                .where(StreamSessionModel.id == session_id)
                .execution_options(populate_existing=True)
            )
            if model is None:
                return None
            model.status = status
            if started_at is not None:
                model.started_at = started_at
            if ended_at is not None:
                model.ended_at = ended_at
            await self.db.flush()
            await self.db.refresh(model)
            return model.to_entity()
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to update stream session status", cause=e) from e
