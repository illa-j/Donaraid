import secrets
from datetime import UTC, datetime
from uuid import uuid7

from adapters.database import DatabaseManager
from adapters.database.repositories import (
    CharacterRepository,
    LiveChannelRepository,
    LiveExtensionConnectionRepository,
    OverlayRepository,
    UserRepository,
)
from domain.entities import (
    Character,
    LiveChannel,
    LiveExtensionConnection,
    Overlay,
    User,
)
from domain.enums import LivePlatform
from domain.security import TokenManager


async def test_live_extension_connection_repository_crud_and_queries(
    db: DatabaseManager,
) -> None:
    user = await UserRepository(db).create(
        User(id=uuid7(), first_name="Alice", telegram_id=7001)
    )
    other = await UserRepository(db).create(
        User(id=uuid7(), first_name="Bob", telegram_id=7002)
    )
    character = await CharacterRepository(db).create(
        Character(
            id=uuid7(),
            user_id=user.id,
            name="Alice Hero",
            model_url="https://cdn.example/model.glb",
        )
    )
    channel = await LiveChannelRepository(db).create(
        LiveChannel(
            id=uuid7(),
            user_id=user.id,
            platform=LivePlatform.TIKTOK_LIVE,
            external_channel_id="extension-channel",
        )
    )
    raw_token = secrets.token_urlsafe(32)
    overlay = await OverlayRepository(db).create(
        Overlay(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            channel_id=channel.id,
            token=raw_token,
            ingest_token_hash=TokenManager.hash_token("ingest-token"),
        )
    )
    repository = LiveExtensionConnectionRepository(db)
    connection = await repository.create(
        LiveExtensionConnection(
            id=uuid7(),
            user_id=user.id,
            overlay_id=overlay.id,
            token_hash=TokenManager.hash_token("extension-token"),
            name="Chrome",
        )
    )
    assert connection.name == "Chrome"
    assert connection.created_at is not None
    assert (
        await repository.find_by_token_hash(TokenManager.hash_token("extension-token"))
        == connection
    )
    assert await repository.find_by_token_hash("missing") is None
    assert await repository.find_by_id_for_user(connection.id, user.id) == connection
    assert await repository.find_by_id_for_user(connection.id, other.id) is None
    assert [item.id for item in await repository.list_by_user(user.id)] == [
        connection.id
    ]
    assert [item.id for item in await repository.list_active_by_user(user.id)] == [
        connection.id
    ]
    assert await repository.count_by_user(user.id) == 1
    assert await repository.count_by_user(other.id) == 0

    updated = await repository.update(
        connection,
        last_used_at=datetime.now(UTC),
        revoked_at=datetime.now(UTC),
    )
    assert updated.is_active is False
    assert await repository.list_active_by_user(user.id) == []
    assert [item.id for item in await repository.list_by_user(user.id)] == [
        connection.id
    ]
    assert await repository.delete(connection.id) is True
