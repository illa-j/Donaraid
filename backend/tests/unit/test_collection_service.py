from unittest.mock import AsyncMock
from uuid import uuid7

import pytest

from domain.entities import Character, Collection
from domain.services.collection import CollectionService


def _service() -> tuple[
    CollectionService, AsyncMock, AsyncMock, AsyncMock
]:
    repository = AsyncMock()
    character_repository = AsyncMock()
    uow = AsyncMock()
    service = CollectionService(repository, character_repository, uow)
    return service, repository, character_repository, uow


async def test_collection_service_membership_and_update_branches() -> None:
    service, repository, character_repository, uow = _service()
    user_id = uuid7()
    collection = Collection(
        id=uuid7(), user_id=user_id, name="Favorites"
    )
    character = Character(
        id=uuid7(),
        user_id=user_id,
        name="Hero",
        model_url="https://cdn.example/model.glb",
    )
    repository.get_by_id.return_value = collection
    repository.find_by_id_for_user.return_value = collection
    repository.list_character_ids.return_value = [character.id]
    repository.add_character.return_value = True
    repository.remove_character.return_value = True
    repository.update.return_value = collection
    repository.replace_characters.return_value = None
    character_repository.get_by_id.return_value = character

    added = await service.add_character(collection.id, character.id)
    assert added.character_ids == [character.id]
    repository.add_character.assert_awaited_with(
        collection.id, character.id
    )
    uow.commit.assert_awaited()

    repository.add_character.side_effect = RuntimeError("add")
    with pytest.raises(RuntimeError):
        await service.add_character(collection.id, character.id)
    uow.rollback.assert_awaited()

    repository.add_character.side_effect = None
    await service.remove_character(collection.id, character.id)
    repository.remove_character.assert_awaited_with(
        collection.id, character.id
    )

    repository.remove_character.side_effect = RuntimeError("remove")
    with pytest.raises(RuntimeError):
        await service.remove_character(collection.id, character.id)
    uow.rollback.assert_awaited()

    repository.remove_character.side_effect = None
    await service.add_character_for_user(
        user_id, collection.id, character.id
    )
    await service.remove_character_for_user(
        user_id, collection.id, character.id
    )

    repository.add_character.side_effect = RuntimeError("add")
    with pytest.raises(RuntimeError):
        await service.add_character_for_user(
            user_id, collection.id, character.id
        )
    repository.add_character.side_effect = None
    repository.remove_character.side_effect = RuntimeError("remove")
    with pytest.raises(RuntimeError):
        await service.remove_character_for_user(
            user_id, collection.id, character.id
        )
    repository.remove_character.side_effect = None

    updated = await service.update(
        collection.id, character_ids=[character.id]
    )
    assert updated.character_ids == [character.id]
    repository.replace_characters.assert_awaited_with(
        collection.id, [character.id]
    )

    repository.replace_characters.side_effect = RuntimeError("replace")
    with pytest.raises(RuntimeError):
        await service.update(collection.id, character_ids=[character.id])
    uow.rollback.assert_awaited()

    repository.replace_characters.side_effect = None
    repository.update.side_effect = RuntimeError("update")
    with pytest.raises(RuntimeError):
        await service.update(collection.id, name="New name")
    uow.rollback.assert_awaited()
