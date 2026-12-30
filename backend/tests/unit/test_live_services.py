from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any
from unittest.mock import AsyncMock
from uuid import uuid7

import pytest
from sqlalchemy.exc import IntegrityError

from domain.entities import (
    Character,
    IncomingLiveEvent,
    LiveChannel,
    LiveEvent,
    LiveTrigger,
    Overlay,
    OverlayAction,
)
from domain.enums import (
    LiveEventStatus,
    LiveEventType,
    LivePlatform,
)
from domain.exceptions import (
    DatabaseError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)
from domain.security import TokenManager
from domain.services import (
    LiveEventService,
    MaintenanceService,
    OverlayActionService,
    OverlayService,
)


def _overlay(*, active: bool = True) -> Overlay:
    return Overlay(
        id=uuid7(),
        user_id=uuid7(),
        character_id=uuid7(),
        channel_id=uuid7(),
        token="o" * 32,
        is_active=active,
        ingest_token_hash=TokenManager.hash_token("ingest-token"),
    )


def _channel(*, active: bool = True) -> LiveChannel:
    return LiveChannel(
        id=uuid7(),
        user_id=uuid7(),
        platform=LivePlatform.TIKTOK_LIVE,
        external_channel_id="channel-1",
        is_active=active,
    )


def _trigger(
    overlay: Overlay,
    *,
    ttl: int = 60,
    priority: int = 0,
) -> LiveTrigger:
    return LiveTrigger(
        id=uuid7(),
        user_id=overlay.user_id,
        character_id=overlay.character_id,
        platform=LivePlatform.TIKTOK_LIVE,
        event_type=LiveEventType.GIFT,
        event_key="rose",
        event_name="Rose",
        line="Hello",
        queue_ttl_seconds=ttl,
        priority=priority,
    )


def _incoming(**overrides: object) -> IncomingLiveEvent:
    data: dict[str, object] = {
        "event_type": LiveEventType.GIFT,
        "event_key": " ROSE ",
        "event_name": "",
        "occurred_at": datetime.now(UTC),
    }
    data.update(overrides)
    return IncomingLiveEvent(**data)  # type: ignore[arg-type]


def _event_service(
    *,
    overlay: Overlay | None = None,
    channel: LiveChannel | None = None,
    triggers: list[LiveTrigger] | None = None,
    notifier: AsyncMock | None = None,
) -> tuple[Any, ...]:
    overlay = overlay or _overlay()
    channel = channel or _channel()
    repository = AsyncMock()
    repository.create.side_effect = lambda event: event
    repository.list_by_user.return_value = []
    repository.count_by_user.return_value = 0
    overlay_repository = AsyncMock()
    overlay_repository.find_by_ingest_token_hash.return_value = overlay
    overlay_repository.find_by_id_for_user.return_value = overlay
    overlay_repository.update.return_value = overlay
    channel_repository = AsyncMock()
    channel_repository.find_by_id_for_user.return_value = channel
    trigger_repository = AsyncMock()
    trigger_repository.find_all_matching.return_value = triggers or []
    action_repository = AsyncMock()
    action_repository.create.side_effect = lambda action: action
    uow = AsyncMock()
    notifier = notifier if notifier is not None else AsyncMock()
    service = LiveEventService(
        repository,
        overlay_repository,
        channel_repository,
        trigger_repository,
        action_repository,
        uow,
        notifier,
    )
    return (
        service,
        repository,
        overlay_repository,
        channel_repository,
        trigger_repository,
        action_repository,
        uow,
        notifier,
        overlay,
        channel,
    )


async def test_ingest_creates_actions_for_all_matching_triggers() -> None:
    overlay = _overlay()
    triggers = [_trigger(overlay, ttl=60, priority=10), _trigger(overlay, ttl=0)]
    (
        service,
        repository,
        overlay_repository,
        _channel_repository,
        trigger_repository,
        action_repository,
        uow,
        notifier,
        _overlay_entity,
        channel,
    ) = _event_service(overlay=overlay, triggers=triggers)

    result = await service.ingest("ingest-token", _incoming())

    assert result.duplicate is False
    assert result.actions_created == 2
    assert result.event.event_key == "rose"
    assert result.event.event_name == "rose"
    assert result.event.platform is channel.platform
    assert result.event.status is LiveEventStatus.QUEUED
    assert result.event.processed_at is not None
    trigger_repository.find_all_matching.assert_awaited_once_with(
        overlay.user_id,
        overlay.character_id,
        channel.platform,
        LiveEventType.GIFT,
        "rose",
    )
    actions = [call.args[0] for call in action_repository.create.call_args_list]
    assert [action.priority for action in actions] == [10, 0]
    assert actions[0].expires_at is not None
    assert actions[0].expires_at > datetime.now(UTC)
    assert actions[1].expires_at is None
    assert actions[0].event_id == result.event.id
    assert actions[0].overlay_id == overlay.id
    overlay_repository.update.assert_awaited_once()
    uow.commit.assert_awaited_once()
    notifier.notify.assert_awaited_once_with(overlay.id)
    repository.find_by_external_event_id.assert_not_awaited()


async def test_ingest_marks_event_ignored_without_triggers() -> None:
    service, *_rest = _event_service()
    notifier = _rest[6]

    result = await service.ingest("ingest-token", _incoming())

    assert result.actions_created == 0
    assert result.event.status is LiveEventStatus.IGNORED
    notifier.notify.assert_not_awaited()


async def test_ingest_rejects_invalid_token_inactive_overlay_and_channel() -> None:
    service, _repo, overlay_repo, channel_repo, *_ = _event_service()
    overlay_repo.find_by_ingest_token_hash.return_value = None
    with pytest.raises(UnauthorizedError):
        await service.ingest("bad", _incoming())

    overlay = _overlay(active=False)
    overlay_repo.find_by_ingest_token_hash.return_value = overlay
    with pytest.raises(ForbiddenError):
        await service.ingest("ingest-token", _incoming())

    overlay_repo.find_by_ingest_token_hash.return_value = _overlay()
    channel_repo.find_by_id_for_user.return_value = None
    with pytest.raises(ForbiddenError):
        await service.ingest("ingest-token", _incoming())

    channel_repo.find_by_id_for_user.return_value = _channel(active=False)
    with pytest.raises(ForbiddenError):
        await service.ingest("ingest-token", _incoming())


async def test_ingest_for_overlay_branches() -> None:
    service, *_rest = _event_service()
    overlay_repo = _rest[1]
    channel_repo = _rest[2]
    repo = _rest[0]
    uow = _rest[5]
    overlay = overlay_repo.find_by_id_for_user.return_value

    overlay_repo.find_by_id_for_user.return_value = None
    with pytest.raises(NotFoundError):
        await service.ingest_for_overlay(overlay.user_id, overlay.id, _incoming())

    overlay_repo.find_by_id_for_user.return_value = _overlay(active=False)
    with pytest.raises(ForbiddenError):
        await service.ingest_for_overlay(overlay.user_id, overlay.id, _incoming())

    overlay_repo.find_by_id_for_user.return_value = overlay
    channel_repo.find_by_id_for_user.return_value = None
    with pytest.raises(ForbiddenError):
        await service.ingest_for_overlay(overlay.user_id, overlay.id, _incoming())

    channel_repo.find_by_id_for_user.return_value = _channel()
    result = await service.ingest_for_overlay(overlay.user_id, overlay.id, _incoming())
    assert result.event.status is LiveEventStatus.IGNORED
    assert repo.create.await_count == 1
    assert uow.commit.await_count == 1


async def test_ingest_duplicate_event_is_idempotent() -> None:
    overlay = _overlay()
    service, repo, overlay_repo, *_rest = _event_service(overlay=overlay)
    existing = LiveEvent(
        id=uuid7(),
        overlay_id=overlay.id,
        platform=LivePlatform.TIKTOK_LIVE,
        event_type=LiveEventType.GIFT,
        event_key="rose",
        event_name="Rose",
        occurred_at=datetime.now(UTC),
    )
    repo.find_by_external_event_id.return_value = existing
    notifier = _rest[4]
    action_repo = _rest[2]
    uow = _rest[3]

    result = await service.ingest(
        "ingest-token", _incoming(external_event_id="event-1")
    )

    assert result.duplicate is True
    assert result.event is existing
    assert result.actions_created == 0
    repo.create.assert_not_awaited()
    action_repo.create.assert_not_awaited()
    overlay_repo.update.assert_awaited_once()
    uow.commit.assert_awaited_once()
    notifier.notify.assert_not_awaited()


async def test_ingest_duplicate_touch_failure_rolls_back() -> None:
    service, _repo, overlay_repo, *_rest = _event_service()
    overlay_repo.find_by_external_event_id = AsyncMock()
    service.repository.find_by_external_event_id.return_value = LiveEvent(
        id=uuid7(),
        overlay_id=overlay_repo.find_by_ingest_token_hash.return_value.id,
        platform=LivePlatform.TIKTOK_LIVE,
        event_type=LiveEventType.GIFT,
        event_key="rose",
        event_name="Rose",
        occurred_at=datetime.now(UTC),
    )
    overlay_repo.update.side_effect = RuntimeError("update failed")
    uow = _rest[3]

    with pytest.raises(RuntimeError, match="update failed"):
        await service.ingest("ingest-token", _incoming(external_event_id="event-1"))
    uow.rollback.assert_awaited_once()


async def test_ingest_validates_normalized_event_key() -> None:
    service, *_ = _event_service()
    with pytest.raises(ValidationError, match="Event key"):
        await service.ingest("ingest-token", _incoming(event_key="   "))


async def test_ingest_validates_amount_currency_pair() -> None:
    service, *_ = _event_service()
    with pytest.raises(ValidationError, match="amount and currency"):
        await service.ingest(
            "ingest-token",
            _incoming(amount=Decimal("1.00"), currency=None),
        )
    with pytest.raises(ValidationError, match="amount and currency"):
        await service.ingest(
            "ingest-token",
            _incoming(amount=None, currency="USD"),
        )


async def test_ingest_handles_concurrent_duplicate_integrity_error() -> None:
    overlay = _overlay()
    channel = _channel()
    service, repo, *_rest = _event_service(overlay=overlay, channel=channel)
    existing = LiveEvent(
        id=uuid7(),
        overlay_id=overlay.id,
        platform=channel.platform,
        event_type=LiveEventType.GIFT,
        event_key="rose",
        event_name="Rose",
        occurred_at=datetime.now(UTC),
    )
    repo.find_by_external_event_id.side_effect = [None, existing]
    repo.create.side_effect = DatabaseError(
        "duplicate", cause=IntegrityError("INSERT", {}, Exception("unique"))
    )
    uow = _rest[4]

    result = await service.ingest(
        "ingest-token", _incoming(external_event_id="event-1")
    )
    assert result.duplicate is True
    assert result.event is existing
    uow.rollback.assert_awaited_once()


async def test_ingest_re_raises_integrity_error_without_existing_event() -> None:
    service, repo, *_rest = _event_service()
    repo.find_by_external_event_id.side_effect = [None, None]
    repo.create.side_effect = DatabaseError(
        "duplicate", cause=IntegrityError("INSERT", {}, Exception("unique"))
    )
    with pytest.raises(DatabaseError):
        await service.ingest("ingest-token", _incoming(external_event_id="event-1"))


async def test_ingest_rolls_back_on_create_and_action_errors() -> None:
    service, repo, *_rest = _event_service()
    repo.create.side_effect = RuntimeError("create failed")
    uow = _rest[4]
    with pytest.raises(RuntimeError, match="create failed"):
        await service.ingest("ingest-token", _incoming())
    uow.rollback.assert_awaited_once()

    overlay = _overlay()
    (
        service,
        _repo,
        _overlay_repo,
        _channel_repo,
        _trigger_repo,
        action_repo,
        uow,
        *_,
    ) = _event_service(
        overlay=overlay,
        triggers=[_trigger(overlay)],
    )
    action_repo.create.side_effect = RuntimeError("action failed")
    with pytest.raises(RuntimeError, match="action failed"):
        await service.ingest("ingest-token", _incoming())
    uow.rollback.assert_awaited_once()


async def test_ingest_notifier_failure_does_not_fail_ingestion() -> None:
    overlay = _overlay()
    notifier = AsyncMock()
    notifier.notify.side_effect = RuntimeError("redis down")
    service, *_rest = _event_service(
        overlay=overlay,
        triggers=[_trigger(overlay)],
        notifier=notifier,
    )
    result = await service.ingest("ingest-token", _incoming())
    assert result.actions_created == 1
    notifier.notify.assert_awaited_once()


async def test_live_event_read_methods_delegate_and_raise() -> None:
    service, repo, *_ = _event_service()
    user_id = uuid7()
    event = LiveEvent(
        id=uuid7(),
        overlay_id=uuid7(),
        platform=LivePlatform.TIKTOK_LIVE,
        event_type=LiveEventType.GIFT,
        event_key="rose",
        event_name="Rose",
        occurred_at=datetime.now(UTC),
    )
    await service.list_for_user(user_id, overlay_id=uuid7())
    await service.count_for_user(user_id)
    repo.list_by_user.assert_awaited_once()
    repo.count_by_user.assert_awaited_once()
    repo.find_by_id_for_user.return_value = event
    assert await service.get_for_user(user_id, event.id) is event
    repo.find_by_id_for_user.return_value = None
    with pytest.raises(NotFoundError):
        await service.get_for_user(user_id, event.id)


async def test_overlay_service_create_and_rotate_ingest_token() -> None:
    repo = AsyncMock()
    character_repo = AsyncMock()
    animation_repo = AsyncMock()
    channel_repo = AsyncMock()
    uow = AsyncMock()
    user_id = uuid7()
    character = Character(
        id=uuid7(),
        user_id=user_id,
        name="Hero",
        model_url="https://cdn.example/model.glb",
    )
    channel = _channel()
    channel.user_id = user_id
    character_repo.find_by_id_for_user.return_value = character
    channel_repo.find_by_id_for_user.return_value = channel
    repo.create.side_effect = lambda entity: entity
    repo.update.side_effect = lambda entity, **fields: entity
    service = OverlayService(repo, character_repo, animation_repo, channel_repo, uow)
    entity = Overlay(
        id=uuid7(),
        user_id=user_id,
        character_id=character.id,
        channel_id=channel.id,
        token="t" * 32,
    )
    created = await service.create_for_user(user_id, entity)
    assert created.ingest_token
    assert created.ingest_token_hash == TokenManager.hash_token(created.ingest_token)
    assert created.ingest_token_created_at is not None
    created_token = created.ingest_token
    uow.commit.assert_awaited_once()

    repo.find_by_id_for_user.return_value = created
    updated = await service.rotate_ingest_token(user_id, created.id)
    assert updated.ingest_token
    assert updated.ingest_token != created_token
    assert repo.update.await_count == 1
    repo.update.side_effect = RuntimeError("update failed")
    with pytest.raises(RuntimeError, match="update failed"):
        await service.rotate_ingest_token(user_id, created.id)
    uow.rollback.assert_awaited_once()


async def test_overlay_service_validation_and_public_errors() -> None:
    repo = AsyncMock()
    character_repo = AsyncMock()
    animation_repo = AsyncMock()
    channel_repo = AsyncMock()
    uow = AsyncMock()
    user_id = uuid7()
    channel_id = uuid7()
    channel = _channel(active=False)
    channel.user_id = user_id
    service = OverlayService(repo, character_repo, animation_repo, channel_repo, uow)
    overlay = Overlay(
        id=uuid7(),
        user_id=user_id,
        character_id=uuid7(),
        channel_id=channel_id,
        token="t" * 32,
    )
    character_repo.find_by_id_for_user.return_value = None
    with pytest.raises(NotFoundError, match="Character"):
        await service.validate_create(overlay)
    character_repo.find_by_id_for_user.return_value = Character(
        id=overlay.character_id,
        user_id=user_id,
        name="Hero",
        model_url="https://cdn.example/model.glb",
    )
    channel_repo.find_by_id_for_user.return_value = None
    with pytest.raises(NotFoundError, match="Live channel"):
        await service.validate_create(overlay)
    channel_repo.find_by_id_for_user.return_value = channel
    with pytest.raises(NotFoundError, match="Live channel"):
        await service.validate_create(overlay)
    await service.validate_update(overlay, {"is_active": False})
    character_repo.get_by_id.return_value = None
    repo.find_by_token.return_value = overlay
    with pytest.raises(NotFoundError, match="Character"):
        await service.get_public(overlay.token)


async def test_overlay_action_service_queue_and_ack_branches() -> None:
    repo = AsyncMock()
    uow = AsyncMock()
    service = OverlayActionService(repo, uow)
    overlay_id = uuid7()
    action = OverlayAction(
        id=uuid7(),
        overlay_id=overlay_id,
        event_id=uuid7(),
        trigger_id=uuid7(),
        animation_id=None,
        line="Hello",
        expires_at=datetime.now(UTC) + timedelta(seconds=30),
    )
    repo.expire_overdue.return_value = 0
    repo.get_next_queued.return_value = action
    assert await service.next_action(overlay_id) is action
    uow.commit.assert_not_awaited()

    repo.expire_overdue.return_value = 2
    assert await service.next_action(overlay_id) is action
    uow.commit.assert_awaited_once()

    repo.expire_overdue.side_effect = RuntimeError("db down")
    with pytest.raises(RuntimeError, match="db down"):
        await service.next_action(overlay_id)
    uow.rollback.assert_awaited_once()

    repo.mark_played.return_value = True
    assert await service.acknowledge(overlay_id, action.id) is True
    repo.mark_played.return_value = False
    assert await service.acknowledge(overlay_id, action.id) is False
    repo.mark_played.side_effect = RuntimeError("ack failure")
    with pytest.raises(RuntimeError, match="ack failure"):
        await service.acknowledge(overlay_id, action.id)


async def test_maintenance_service_batches_and_rolls_back() -> None:
    user_tokens = AsyncMock()
    admin_tokens = AsyncMock()
    actions = AsyncMock()
    events = AsyncMock()
    uow = AsyncMock()
    service = MaintenanceService(user_tokens, admin_tokens, actions, events, uow)
    now = datetime.now(UTC)

    user_tokens.delete_expired.side_effect = [2, 0]
    admin_tokens.delete_expired.side_effect = [0, 0]
    assert await service.cleanup_refresh_tokens(now, batch_size=2) == 2
    assert uow.commit.await_count == 2

    user_tokens.delete_expired.side_effect = RuntimeError("tokens failure")
    with pytest.raises(RuntimeError, match="tokens failure"):
        await service.cleanup_refresh_tokens(now)
    uow.rollback.assert_awaited()

    actions.expire_overdue.side_effect = [2, 0]
    actions.delete_terminal_before.side_effect = [1, 0]
    assert await service.expire_and_cleanup_overlay_actions(
        now, retention_hours=2, batch_size=2
    ) == (2, 1)
    assert uow.commit.await_count == 5

    actions.expire_overdue.side_effect = RuntimeError("actions failure")
    with pytest.raises(RuntimeError, match="actions failure"):
        await service.expire_and_cleanup_overlay_actions(now)

    events.delete_older_than.side_effect = [1, 0]
    assert await service.purge_old_live_events(now, batch_size=5) == 1
    events.delete_older_than.side_effect = RuntimeError("events failure")
    with pytest.raises(RuntimeError, match="events failure"):
        await service.purge_old_live_events(now)
