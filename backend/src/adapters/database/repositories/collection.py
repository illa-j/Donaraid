from uuid import UUID

from sqlalchemy import delete, func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import SQLAlchemyError

from adapters.database.models import (
    CharacterModel,
    CollectionModel,
    collection_characters,
)
from adapters.database.repositories.crud import CrudRepository
from domain.entities import Character, Collection
from domain.exceptions import DatabaseError
from ports.repositories import CollectionRepositoryInterface


class CollectionRepository(
    CrudRepository[CollectionModel, Collection], CollectionRepositoryInterface
):
    model_class = CollectionModel
    entity_class = Collection

    async def list_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Collection]:
        try:
            result = await self.db.scalars(
                select(CollectionModel)
                .where(CollectionModel.user_id == user_id)
                .order_by(CollectionModel.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list collections by user", cause=e) from e

    async def count_by_user(self, user_id: UUID) -> int:
        try:
            count = await self.db.scalar(
                select(func.count())
                .select_from(CollectionModel)
                .where(CollectionModel.user_id == user_id)
            )
            return int(count or 0)
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to count user collections", cause=e) from e

    async def list_public(
        self, skip: int = 0, limit: int = 100
    ) -> list[Collection]:
        try:
            result = await self.db.scalars(
                select(CollectionModel)
                .where(CollectionModel.is_public.is_(True))
                .order_by(CollectionModel.created_at.desc())
                .offset(skip)
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list public collections", cause=e) from e

    async def find_public_by_id(
        self, collection_id: UUID
    ) -> Collection | None:
        try:
            model = await self.db.scalar(
                select(CollectionModel).where(
                    CollectionModel.id == collection_id,
                    CollectionModel.is_public.is_(True),
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find public collection", cause=e) from e

    async def find_by_id_for_user(
        self, collection_id: UUID, user_id: UUID
    ) -> Collection | None:
        try:
            model = await self.db.scalar(
                select(CollectionModel).where(
                    CollectionModel.id == collection_id,
                    CollectionModel.user_id == user_id,
                )
            )
            return model.to_entity() if model else None
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to find user collection", cause=e) from e

    async def add_character(self, collection_id: UUID, character_id: UUID) -> bool:
        try:
            result = await self.db.execute(
                pg_insert(collection_characters)
                .values(collection_id=collection_id, character_id=character_id)
                .on_conflict_do_nothing()
            )
            await self.db.flush()
            return int(result.rowcount or 0) == 1
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to add character to collection", cause=e) from e

    async def remove_character(
        self, collection_id: UUID, character_id: UUID
    ) -> bool:
        try:
            result = await self.db.execute(
                delete(collection_characters)
                .where(
                    collection_characters.c.collection_id == collection_id,
                    collection_characters.c.character_id == character_id,
                )
                .execution_options(synchronize_session=False)
            )
            await self.db.flush()
            return int(result.rowcount or 0) > 0
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to remove character from collection", cause=e
            ) from e

    async def list_characters(
        self, collection_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Character]:
        try:
            result = await self.db.scalars(
                select(CharacterModel)
                .join(
                    collection_characters,
                    CharacterModel.id == collection_characters.c.character_id,
                )
                .where(collection_characters.c.collection_id == collection_id)
                .order_by(CharacterModel.created_at.asc())
                .offset(skip)
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError("Failed to list collection characters", cause=e) from e

    async def list_public_characters(
        self, collection_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Character]:
        try:
            result = await self.db.scalars(
                select(CharacterModel)
                .join(
                    collection_characters,
                    CharacterModel.id == collection_characters.c.character_id,
                )
                .where(
                    collection_characters.c.collection_id == collection_id,
                    CharacterModel.is_public.is_(True),
                )
                .order_by(CharacterModel.created_at.asc())
                .offset(skip)
                .limit(limit)
            )
            return [model.to_entity() for model in result.all()]
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to list public collection characters", cause=e
            ) from e

    async def list_character_ids(
        self, collection_id: UUID
    ) -> list[UUID]:
        try:
            result = await self.db.scalars(
                select(collection_characters.c.character_id).where(
                    collection_characters.c.collection_id == collection_id
                )
            )
            return list(result.all())
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to list collection character ids", cause=e
            ) from e

    async def replace_characters(
        self, collection_id: UUID, character_ids: list[UUID]
    ) -> None:
        try:
            await self.db.execute(
                delete(collection_characters).where(
                    collection_characters.c.collection_id == collection_id
                )
            )
            unique_ids = list(dict.fromkeys(character_ids))
            if unique_ids:
                await self.db.execute(
                    pg_insert(collection_characters).values(
                        [
                            {
                                "collection_id": collection_id,
                                "character_id": character_id,
                            }
                            for character_id in unique_ids
                        ]
                    )
                )
            await self.db.flush()
        except SQLAlchemyError as e:
            raise DatabaseError(
                "Failed to replace collection characters", cause=e
            ) from e
