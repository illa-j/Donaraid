from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import LiveExtensionConnectionModel
from adapters.database.repositories import CrudRepository
from domain.entities import LiveExtensionConnection
from domain.exceptions import DatabaseError
from ports.repositories import LiveExtensionConnectionRepositoryInterface


class LiveExtensionConnectionRepository(
    CrudRepository[LiveExtensionConnectionModel, LiveExtensionConnection],
    LiveExtensionConnectionRepositoryInterface,
):
    model_class = LiveExtensionConnectionModel
    entity_class = LiveExtensionConnection

    async def find_by_token_hash(
        self, token_hash: str
    ) -> LiveExtensionConnection | None:
        try:
            model = await self.db.scalar(
                select(LiveExtensionConnectionModel).where(
                    LiveExtensionConnectionModel.token_hash == token_hash
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to find live extension connection", cause=e
            ) from e

    async def find_by_id_for_user(
        self, record_id: UUID, user_id: UUID
    ) -> LiveExtensionConnection | None:
        try:
            model = await self.db.scalar(
                select(LiveExtensionConnectionModel).where(
                    LiveExtensionConnectionModel.id == record_id,
                    LiveExtensionConnectionModel.user_id == user_id,
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to find user live extension connection", cause=e
            ) from e

    async def list_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[LiveExtensionConnection]:
        try:
            result = await self.db.scalars(
                select(LiveExtensionConnectionModel)
                .where(LiveExtensionConnectionModel.user_id == user_id)
                .order_by(LiveExtensionConnectionModel.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to list live extension connections", cause=e
            ) from e

    async def list_active_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[LiveExtensionConnection]:
        try:
            result = await self.db.scalars(
                select(LiveExtensionConnectionModel)
                .where(
                    LiveExtensionConnectionModel.user_id == user_id,
                    LiveExtensionConnectionModel.revoked_at.is_(None),
                )
                .order_by(LiveExtensionConnectionModel.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to list active live extension connections", cause=e
            ) from e

    async def count_by_user(self, user_id: UUID) -> int:
        try:
            count = await self.db.scalar(
                select(func.count())
                .select_from(LiveExtensionConnectionModel)
                .where(LiveExtensionConnectionModel.user_id == user_id)
            )
            return int(count or 0)
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to count live extension connections", cause=e
            ) from e
