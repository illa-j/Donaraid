from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import LiveTriggerModel
from adapters.database.repositories import CrudRepository
from domain.entities import LiveTrigger
from domain.enums import LiveEventType, LivePlatform
from domain.exceptions import DatabaseError
from ports.repositories import LiveTriggerRepositoryInterface


class LiveTriggerRepository(
    CrudRepository[LiveTriggerModel, LiveTrigger],
    LiveTriggerRepositoryInterface,
):
    model_class = LiveTriggerModel
    entity_class = LiveTrigger

    async def find_all_matching(
        self,
        user_id: UUID,
        character_id: UUID,
        platform: LivePlatform,
        event_type: LiveEventType,
        event_key: str,
    ) -> list[LiveTrigger]:
        try:
            result = await self.db.scalars(
                select(LiveTriggerModel)
                .where(
                    LiveTriggerModel.user_id == user_id,
                    LiveTriggerModel.character_id == character_id,
                    LiveTriggerModel.platform == platform,
                    LiveTriggerModel.event_type == event_type,
                    LiveTriggerModel.event_key == event_key,
                    LiveTriggerModel.is_enabled.is_(True),
                )
                .order_by(
                    LiveTriggerModel.priority.desc(),
                    LiveTriggerModel.created_at.asc(),
                    LiveTriggerModel.id.asc(),
                )
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find matching live triggers", cause=e) from e

    async def find_by_id_for_user(
        self, trigger_id: UUID, user_id: UUID
    ) -> LiveTrigger | None:
        try:
            model = await self.db.scalar(
                select(LiveTriggerModel).where(
                    LiveTriggerModel.id == trigger_id,
                    LiveTriggerModel.user_id == user_id,
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find user live trigger", cause=e) from e

    async def list_by_character(
        self, character_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[LiveTrigger]:
        try:
            result = await self.db.scalars(
                select(LiveTriggerModel)
                .where(LiveTriggerModel.character_id == character_id)
                .order_by(
                    LiveTriggerModel.priority.desc(),
                    LiveTriggerModel.created_at.asc(),
                )
                .offset(skip)
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list character triggers", cause=e) from e

    async def count_by_user(self, user_id: UUID) -> int:
        try:
            count = await self.db.scalar(
                select(func.count())
                .select_from(LiveTriggerModel)
                .where(LiveTriggerModel.user_id == user_id)
            )
            return int(count or 0)
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to count live triggers", cause=e) from e

    async def list_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[LiveTrigger]:
        try:
            result = await self.db.scalars(
                select(LiveTriggerModel)
                .where(LiveTriggerModel.user_id == user_id)
                .order_by(LiveTriggerModel.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list user triggers", cause=e) from e
