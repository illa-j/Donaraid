from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import LiveChannelModel
from adapters.database.repositories.crud import CrudRepository
from domain.entities import LiveChannel
from domain.enums import LivePlatform
from domain.exceptions import DatabaseError
from ports.repositories import LiveChannelRepositoryInterface


class LiveChannelRepository(
    CrudRepository[LiveChannelModel, LiveChannel],
    LiveChannelRepositoryInterface,
):
    model_class = LiveChannelModel
    entity_class = LiveChannel

    async def find_by_external_id(
        self, platform: LivePlatform, external_channel_id: str
    ) -> LiveChannel | None:
        try:
            model = await self.db.scalar(
                select(LiveChannelModel).where(
                    LiveChannelModel.platform == platform,
                    LiveChannelModel.external_channel_id == external_channel_id,
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find live channel", cause=e) from e

    async def find_by_id_for_user(
        self, channel_id: UUID, user_id: UUID
    ) -> LiveChannel | None:
        try:
            model = await self.db.scalar(
                select(LiveChannelModel).where(
                    LiveChannelModel.id == channel_id,
                    LiveChannelModel.user_id == user_id,
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find user live channel", cause=e) from e

    async def count_by_user(self, user_id: UUID) -> int:
        try:
            count = await self.db.scalar(
                select(func.count())
                .select_from(LiveChannelModel)
                .where(LiveChannelModel.user_id == user_id)
            )
            return int(count or 0)
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to count live channels", cause=e) from e

    async def list_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[LiveChannel]:
        try:
            result = await self.db.scalars(
                select(LiveChannelModel)
                .where(LiveChannelModel.user_id == user_id)
                .order_by(LiveChannelModel.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list live channels", cause=e) from e
