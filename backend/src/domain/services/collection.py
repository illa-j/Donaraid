from uuid import UUID

from domain.entities import Character, Collection
from domain.exceptions import NotFoundError
from domain.services.owned import UserOwnedService
from ports.repositories import (
    CharacterRepositoryInterface,
    CollectionRepositoryInterface,
    UnitOfWorkInterface,
)
from ports.services import CollectionServiceInterface

_MISSING = object()


class CollectionService(
    UserOwnedService[Collection], CollectionServiceInterface
):
    repository: CollectionRepositoryInterface

    def __init__(
        self,
        repository: CollectionRepositoryInterface,
        character_repository: CharacterRepositoryInterface,
        uow: UnitOfWorkInterface,
    ) -> None:
        super().__init__(repository, uow)
        self.character_repository = character_repository

    async def _enrich(self, collection: Collection) -> Collection:
        collection.character_ids = await self.repository.list_character_ids(
            collection.id
        )
        return collection

    async def _enrich_many(
        self, collections: list[Collection]
    ) -> list[Collection]:
        return [await self._enrich(item) for item in collections]

    async def _require_accessible_character(
        self, character_id: UUID, user_id: UUID
    ) -> Character:
        character = await self.character_repository.get_by_id(character_id)
        if character is None or (
            character.user_id != user_id and not character.is_public
        ):
            raise NotFoundError("Character not found")
        return character

    async def get(self, record_id: UUID) -> Collection:
        return await self._enrich(await super().get(record_id))

    async def get_for_user(
        self, user_id: UUID, record_id: UUID
    ) -> Collection:
        return await self._enrich(
            await super().get_for_user(user_id, record_id)
        )

    async def list(
        self, skip: int = 0, limit: int = 100
    ) -> list[Collection]:
        return await self._enrich_many(
            await super().list(skip=skip, limit=limit)
        )

    async def list_for_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Collection]:
        return await self._enrich_many(
            await super().list_for_user(user_id, skip=skip, limit=limit)
        )

    async def list_public(
        self, skip: int = 0, limit: int = 100
    ) -> list[Collection]:
        return await self._enrich_many(
            await self.repository.list_public(skip=skip, limit=limit)
        )

    async def get_public(self, collection_id: UUID) -> Collection:
        collection = await self.repository.find_public_by_id(collection_id)
        if collection is None:
            raise NotFoundError("Collection not found")
        return await self._enrich(collection)

    async def list_public_characters(
        self, collection_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[Character]:
        return await self.repository.list_public_characters(
            collection_id, skip=skip, limit=limit
        )

    async def validate_update(
        self, entity: Collection, fields: dict[str, object]
    ) -> None:
        character_ids = fields.get("character_ids")
        if character_ids is None:
            return
        for character_id in character_ids:  # type: ignore[union-attr]
            await self._require_accessible_character(
                character_id,  # type: ignore[arg-type]
                entity.user_id,
            )

    async def _persist_update(
        self, entity: Collection, **fields: object
    ) -> Collection:
        character_ids = fields.pop("character_ids", _MISSING)
        try:
            updated = (
                await self.repository.update(entity, **fields)
                if fields
                else entity
            )
            if character_ids is not _MISSING and character_ids is not None:
                await self.repository.replace_characters(
                    entity.id,
                    list(character_ids),  # type: ignore[arg-type]
                )
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
        return await self._enrich(updated)

    async def add_character(
        self, collection_id: UUID, character_id: UUID
    ) -> Collection:
        collection = await self.get(collection_id)
        await self._require_accessible_character(
            character_id, collection.user_id
        )
        try:
            await self.repository.add_character(collection_id, character_id)
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
        return await self.get(collection_id)

    async def remove_character(
        self, collection_id: UUID, character_id: UUID
    ) -> Collection:
        await self.get(collection_id)
        try:
            await self.repository.remove_character(collection_id, character_id)
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
        return await self.get(collection_id)

    async def add_character_for_user(
        self, user_id: UUID, collection_id: UUID, character_id: UUID
    ) -> Collection:
        collection = await self.get_for_user(user_id, collection_id)
        await self._require_accessible_character(character_id, user_id)
        try:
            await self.repository.add_character(collection_id, character_id)
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
        return await self.get_for_user(user_id, collection_id)

    async def remove_character_for_user(
        self, user_id: UUID, collection_id: UUID, character_id: UUID
    ) -> Collection:
        await self.get_for_user(user_id, collection_id)
        try:
            await self.repository.remove_character(collection_id, character_id)
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
        return await self.get_for_user(user_id, collection_id)
