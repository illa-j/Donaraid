from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import CharacterModel
from adapters.database.repositories.crud import CrudRepository
from domain.entities import Character
from domain.exceptions import DatabaseError
from ports.repositories import CharacterRepositoryInterface


class CharacterRepository(
    CrudRepository[CharacterModel, Character], CharacterRepositoryInterface
):
    model_class = CharacterModel
    entity_class = Character

    async def list_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Character]:
        try:
            result = await self.db.scalars(
                select(CharacterModel)
                .where(CharacterModel.user_id == user_id)
                .order_by(CharacterModel.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list characters by user", cause=e) from e

    async def count_by_user(self, user_id: UUID) -> int:
        try:
            count = await self.db.scalar(
                select(func.count())
                .select_from(CharacterModel)
                .where(CharacterModel.user_id == user_id)
            )
            return int(count or 0)
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to count user characters", cause=e) from e

    async def list_public(
        self, skip: int = 0, limit: int = 100
    ) -> list[Character]:
        try:
            result = await self.db.scalars(
                select(CharacterModel)
                .where(CharacterModel.is_public.is_(True))
                .order_by(CharacterModel.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list public characters", cause=e) from e

    async def find_public_by_id(
        self, character_id: UUID
    ) -> Character | None:
        try:
            model = await self.db.scalar(
                select(CharacterModel).where(
                    CharacterModel.id == character_id,
                    CharacterModel.is_public.is_(True),
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find public character", cause=e) from e

    async def find_by_id_for_user(
        self, character_id: UUID, user_id: UUID
    ) -> Character | None:
        try:
            model = await self.db.scalar(
                select(CharacterModel).where(
                    CharacterModel.id == character_id,
                    CharacterModel.user_id == user_id,
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find user character", cause=e) from e
