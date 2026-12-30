from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import OverlayModel
from adapters.database.repositories import CrudRepository
from domain.entities import Overlay
from domain.exceptions import DatabaseError
from ports.repositories import OverlayRepositoryInterface


class OverlayRepository(
    CrudRepository[OverlayModel, Overlay], OverlayRepositoryInterface
):
    model_class = OverlayModel
    entity_class = Overlay

    async def find_by_token(self, token: str) -> Overlay | None:
        try:
            model = await self.db.scalar(
                select(OverlayModel).where(OverlayModel.token == token)
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find overlay by token", cause=e) from e

    async def find_by_ingest_token_hash(self, token_hash: str) -> Overlay | None:
        try:
            model = await self.db.scalar(
                select(OverlayModel).where(OverlayModel.ingest_token_hash == token_hash)
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to find overlay by ingest token", cause=e
            ) from e

    async def find_by_id_for_user(
        self, overlay_id: UUID, user_id: UUID
    ) -> Overlay | None:
        try:
            model = await self.db.scalar(
                select(OverlayModel).where(
                    OverlayModel.id == overlay_id,
                    OverlayModel.user_id == user_id,
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find user overlay", cause=e) from e

    async def count_by_user(self, user_id: UUID) -> int:
        try:
            count = await self.db.scalar(
                select(func.count())
                .select_from(OverlayModel)
                .where(OverlayModel.user_id == user_id)
            )
            return int(count or 0)
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to count overlays", cause=e) from e

    async def list_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Overlay]:
        try:
            result = await self.db.scalars(
                select(OverlayModel)
                .where(OverlayModel.user_id == user_id)
                .order_by(OverlayModel.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list overlays", cause=e) from e
