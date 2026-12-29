from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import AnimationModel, CharacterModel
from adapters.database.repositories.crud import CrudRepository
from domain.entities import Animation
from domain.exceptions import DatabaseError
from ports.repositories import AnimationRepositoryInterface


class AnimationRepository(
    CrudRepository[AnimationModel, Animation], AnimationRepositoryInterface
):
    model_class = AnimationModel
    entity_class = Animation

    async def list_by_character(
        self, character_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Animation]:
        try:
            result = await self.db.scalars(
                select(AnimationModel)
                .where(AnimationModel.character_id == character_id)
                .order_by(AnimationModel.created_at.asc())
                .offset(skip)
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list character animations", cause=e) from e

    async def find_by_id_for_user(
        self, animation_id: UUID, user_id: UUID
    ) -> Animation | None:
        try:
            model = await self.db.scalar(
                select(AnimationModel)
                .join(
                    CharacterModel,
                    AnimationModel.character_id == CharacterModel.id,
                )
                .where(
                    AnimationModel.id == animation_id,
                    CharacterModel.user_id == user_id,
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find user animation", cause=e) from e
