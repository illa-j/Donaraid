import json
from datetime import UTC, datetime
from unittest.mock import AsyncMock
from uuid import uuid7

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from adapters.database.models import LiveExtensionConnectionModel
from adapters.redis import RedisExtensionPairingStore
from domain.entities import (
    ExtensionPairingPayload,
    LiveExtensionConnection,
    Overlay,
)
from domain.exceptions import (
    NotFoundError,
    ServiceUnavailableError,
    TextValidationError,
    UnauthorizedError,
    ValidationError,
)
from domain.security import TokenManager
from domain.services import LiveExtensionService


def _overlay(overlay_id, user_id) -> Overlay:
    return Overlay(
        id=overlay_id,
        user_id=user_id,
        character_id=uuid7(),
        channel_id=uuid7(),
        token="o" * 32,
        ingest_token_hash=TokenManager.hash_token("ingest-token"),
    )


def _service():
    connections = AsyncMock()
    connections.create.side_effect = lambda connection: connection
    overlay_repo = AsyncMock()
    overlay_repo.find_by_id_for_user.return_value = _overlay(uuid7(), uuid7())
    store = AsyncMock()
    uow = AsyncMock()
    service = LiveExtensionService(connections, overlay_repo, store, uow)
    return service, connections, overlay_repo, store, uow


async def test_create_pairing_code_saves_hashed_code() -> None:
    service, _connections, overlay_repo, store, _uow = _service()
    user_id = uuid7()
    overlay_id = uuid7()
    overlay_repo.find_by_id_for_user.return_value = _overlay(overlay_id, user_id)

    pairing = await service.create_pairing_code(user_id, overlay_id)

    assert len(pairing.code) == 9
    assert pairing.code[4] == "-"
    assert pairing.expires_at.tzinfo is not None
    overlay_repo.find_by_id_for_user.assert_awaited_once_with(overlay_id, user_id)
    store.save.assert_awaited_once()
    code_hash, payload = store.save.call_args.args
    raw_code = pairing.code.replace("-", "")
    assert code_hash == TokenManager.hash_token(raw_code)
    assert payload == ExtensionPairingPayload(user_id=user_id, overlay_id=overlay_id)
    assert store.save.call_args.kwargs["ttl_seconds"] == 600


async def test_create_pairing_code_rejects_unknown_overlay() -> None:
    service, _connections, overlay_repo, store, _uow = _service()
    overlay_repo.find_by_id_for_user.return_value = None

    with pytest.raises(NotFoundError):
        await service.create_pairing_code(uuid7(), uuid7())
    store.save.assert_not_awaited()


async def test_pair_consumes_code_and_creates_connection() -> None:
    service, connections, overlay_repo, store, uow = _service()
    user_id = uuid7()
    overlay_id = uuid7()
    overlay_repo.find_by_id_for_user.return_value = _overlay(overlay_id, user_id)
    store.consume.return_value = ExtensionPairingPayload(
        user_id=user_id, overlay_id=overlay_id
    )

    result = await service.pair("abcd-efgh", "  Chrome  ")

    store.consume.assert_awaited_once_with(TokenManager.hash_token("ABCDEFGH"))
    assert result.token
    assert result.connection.user_id == user_id
    assert result.connection.overlay_id == overlay_id
    assert result.connection.name == "Chrome"
    assert result.connection.token_hash == TokenManager.hash_token(result.token)
    connections.create.assert_awaited_once()
    uow.commit.assert_awaited_once()


async def test_pair_rejects_invalid_expired_and_orphaned_codes() -> None:
    service, _connections, overlay_repo, store, _uow = _service()
    with pytest.raises(UnauthorizedError):
        await service.pair("---")
    store.consume.assert_not_awaited()

    store.consume.return_value = None
    with pytest.raises(UnauthorizedError):
        await service.pair("abcd-efgh")

    store.consume.return_value = ExtensionPairingPayload(
        user_id=uuid7(), overlay_id=uuid7()
    )
    overlay_repo.find_by_id_for_user.return_value = None
    with pytest.raises(NotFoundError):
        await service.pair("abcd-efgh")


async def test_pair_rolls_back_when_connection_create_fails() -> None:
    service, connections, overlay_repo, store, uow = _service()
    user_id = uuid7()
    overlay_id = uuid7()
    overlay_repo.find_by_id_for_user.return_value = _overlay(overlay_id, user_id)
    store.consume.return_value = ExtensionPairingPayload(
        user_id=user_id, overlay_id=overlay_id
    )
    connections.create.side_effect = RuntimeError("db down")

    with pytest.raises(RuntimeError):
        await service.pair("abcd-efgh")
    uow.rollback.assert_awaited_once()
    uow.commit.assert_not_awaited()


async def test_list_and_revoke_connections() -> None:
    service, connections, _overlay_repo, _store, uow = _service()
    user_id = uuid7()
    connection = LiveExtensionConnection(
        id=uuid7(),
        user_id=user_id,
        overlay_id=uuid7(),
        token_hash=TokenManager.hash_token("token"),
    )
    connections.list_active_by_user.return_value = [connection]

    listed = await service.list_connections(user_id, skip=1, limit=5)
    assert listed == [connection]
    connections.list_active_by_user.assert_awaited_once_with(user_id, skip=1, limit=5)

    connections.find_by_id_for_user.return_value = None
    with pytest.raises(NotFoundError):
        await service.revoke_connection(user_id, connection.id)

    connections.find_by_id_for_user.return_value = connection
    await service.revoke_connection(user_id, connection.id)
    connections.update.assert_awaited_once()
    assert connections.update.call_args.kwargs["revoked_at"] is not None
    uow.commit.assert_awaited_once()

    connections.update.reset_mock()
    revoked = LiveExtensionConnection(
        id=connection.id,
        user_id=user_id,
        overlay_id=connection.overlay_id,
        token_hash=connection.token_hash,
        revoked_at=datetime.now(UTC),
    )
    connections.find_by_id_for_user.return_value = revoked
    await service.revoke_connection(user_id, connection.id)
    connections.update.assert_not_awaited()

    connections.find_by_id_for_user.return_value = connection
    connections.update.side_effect = RuntimeError("db down")
    with pytest.raises(RuntimeError):
        await service.revoke_connection(user_id, connection.id)


class FakeRedis:
    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.expirations: dict[str, int] = {}
        self.fail = False

    async def set(self, key: str, value: str, *, ex: int) -> bool:
        if self.fail:
            raise RedisConnectionError("down")
        self.values[key] = value
        self.expirations[key] = ex
        return True

    async def getdel(self, key: str) -> str | None:
        if self.fail:
            raise RedisConnectionError("down")
        return self.values.pop(key, None)


async def test_redis_extension_pairing_store_round_trip() -> None:
    redis = FakeRedis()
    store = RedisExtensionPairingStore(redis)  # type: ignore[arg-type]
    payload = ExtensionPairingPayload(user_id=uuid7(), overlay_id=uuid7())

    with pytest.raises(ValidationError):
        await store.save("hash", payload, ttl_seconds=0)

    await store.save("hash", payload, ttl_seconds=60)
    key = "donaraid:live:extension:pairing:hash"
    assert redis.expirations[key] == 60
    assert await store.consume("hash") == payload
    assert await store.consume("hash") is None

    redis.values[key] = "not-json"
    assert await store.consume("hash") is None
    redis.values[key] = json.dumps(["not", "object"])
    assert await store.consume("hash") is None
    redis.values[key] = json.dumps({"user_id": "bad", "overlay_id": "bad"})
    assert await store.consume("hash") is None

    redis.fail = True
    with pytest.raises(ServiceUnavailableError):
        await store.save("hash", payload, ttl_seconds=60)
    with pytest.raises(ServiceUnavailableError):
        await store.consume("hash")


def test_live_extension_connection_model_validators() -> None:
    with pytest.raises(TextValidationError):
        LiveExtensionConnectionModel(
            id=uuid7(),
            user_id=uuid7(),
            overlay_id=uuid7(),
            token_hash="short",
        )
    with pytest.raises(TextValidationError):
        LiveExtensionConnectionModel(
            id=uuid7(),
            user_id=uuid7(),
            overlay_id=uuid7(),
            token_hash="a" * 64,
            name="   ",
        )
