import secrets
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid7

import pytest

from adapters.database import DatabaseManager
from adapters.database.models import (
    LiveChannelModel,
    LiveEventModel,
    LiveTriggerModel,
    OverlayActionModel,
    OverlayModel,
)
from adapters.database.repositories import (
    AnimationRepository,
    CharacterRepository,
    LiveChannelRepository,
    LiveEventRepository,
    LiveTriggerRepository,
    OverlayActionRepository,
    OverlayRepository,
    UserRepository,
)
from domain.entities import (
    Animation,
    Character,
    LiveChannel,
    LiveEvent,
    LiveTrigger,
    Overlay,
    OverlayAction,
    User,
)
from domain.enums import (
    LiveEventStatus,
    LiveEventType,
    LivePlatform,
    OverlayActionStatus,
)
from domain.exceptions import (
    NumberValidationError,
    TextValidationError,
    URLValidationError,
)
from domain.security import TokenManager


async def _create_user(db: DatabaseManager) -> User:
    return await UserRepository(db).create(
        User(id=uuid7(), first_name="Alice", telegram_id=1001)
    )


async def _create_character(
    db: DatabaseManager, user_id, name: str = "Hero"
) -> Character:
    return await CharacterRepository(db).create(
        Character(
            id=uuid7(),
            user_id=user_id,
            name=name,
            model_url="https://cdn.example/model.glb",
        )
    )


async def _create_channel(
    db: DatabaseManager,
    user_id,
    *,
    platform: LivePlatform = LivePlatform.TIKTOK_LIVE,
    external_id: str = "channel-1",
) -> LiveChannel:
    return await LiveChannelRepository(db).create(
        LiveChannel(
            id=uuid7(),
            user_id=user_id,
            platform=platform,
            external_channel_id=external_id,
            handle="alice",
            display_name="Alice",
            avatar_url="https://cdn.example/avatar.jpg",
        )
    )


async def _create_overlay(
    db: DatabaseManager, user_id, character_id, channel_id
) -> Overlay:
    raw_token = secrets.token_urlsafe(32)
    return await OverlayRepository(db).create(
        Overlay(
            id=uuid7(),
            user_id=user_id,
            character_id=character_id,
            channel_id=channel_id,
            token=raw_token,
            ingest_token_hash=TokenManager.hash_token("ingest-" + raw_token),
        )
    )


async def test_live_channel_repository(db: DatabaseManager) -> None:
    user = await _create_user(db)
    other = await UserRepository(db).create(
        User(id=uuid7(), first_name="Bob", telegram_id=2002)
    )
    channels = LiveChannelRepository(db)
    channel = await _create_channel(db, user.id)

    assert (
        await channels.find_by_external_id(LivePlatform.TIKTOK_LIVE, "channel-1")
        == channel
    )
    assert await channels.find_by_external_id(LivePlatform.YOUTUBE, "channel-1") is None
    assert await channels.find_by_id_for_user(channel.id, user.id) == channel
    assert await channels.find_by_id_for_user(channel.id, other.id) is None
    assert [item.id for item in await channels.list_by_user(user.id)] == [channel.id]

    with pytest.raises(URLValidationError):
        LiveChannelModel(
            id=uuid7(),
            user_id=user.id,
            platform=LivePlatform.YOUTUBE,
            external_channel_id="bad-avatar",
            avatar_url="not-a-url",
        )
    with pytest.raises(TextValidationError):
        LiveChannelModel(
            id=uuid7(),
            user_id=user.id,
            platform=LivePlatform.YOUTUBE,
            external_channel_id="   ",
        )


async def test_overlay_repository(db: DatabaseManager) -> None:
    user = await _create_user(db)
    other = await UserRepository(db).create(
        User(id=uuid7(), first_name="Bob", telegram_id=2002)
    )
    character = await _create_character(db, user.id)
    channel = await _create_channel(db, user.id)
    overlays = OverlayRepository(db)
    overlay = await _create_overlay(db, user.id, character.id, channel.id)

    assert await overlays.find_by_token(overlay.token) == overlay
    assert await overlays.find_by_token("missing-token") is None
    assert overlay.ingest_token_hash is not None
    assert (
        await overlays.find_by_ingest_token_hash(overlay.ingest_token_hash) == overlay
    )
    assert await overlays.find_by_ingest_token_hash("missing-hash") is None
    assert await overlays.find_by_id_for_user(overlay.id, user.id) == overlay
    assert await overlays.find_by_id_for_user(overlay.id, other.id) is None
    assert [item.id for item in await overlays.list_by_user(user.id)] == [overlay.id]

    with pytest.raises(TextValidationError):
        OverlayModel(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            channel_id=channel.id,
            token="too-short",
        )
    with pytest.raises(TextValidationError):
        OverlayModel(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            channel_id=channel.id,
            token="a" * 32,
            ingest_token_hash="short",
        )


async def test_live_trigger_repository(db: DatabaseManager) -> None:
    user = await _create_user(db)
    other = await UserRepository(db).create(
        User(id=uuid7(), first_name="Bob", telegram_id=2002)
    )
    character = await _create_character(db, user.id)
    animation = await AnimationRepository(db).create(
        Animation(
            id=uuid7(),
            character_id=character.id,
            name="Wave",
            file_url="https://cdn.example/wave.glb",
        )
    )
    triggers = LiveTriggerRepository(db)

    low_trigger = await triggers.create(
        LiveTrigger(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            event_key="rose",
            event_name="Rose",
            animation_id=animation.id,
            line="Aww, a rose for me?",
            queue_ttl_seconds=5,
            priority=1,
        )
    )
    high_trigger = await triggers.create(
        LiveTrigger(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            event_key="rose",
            event_name="Rose high priority",
            line="Big rose!",
            queue_ttl_seconds=0,
            priority=10,
        )
    )
    follow_trigger = await triggers.create(
        LiveTrigger(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.FOLLOW,
            event_key="follow",
            event_name="New follower",
            line="Welcome!",
        )
    )
    paid_trigger = await triggers.create(
        LiveTrigger(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            platform=LivePlatform.YOUTUBE,
            event_type=LiveEventType.PAID_FOLLOW,
            event_key="membership",
            event_name="Membership",
            animation_id=animation.id,
        )
    )

    assert [
        item.id
        for item in await triggers.find_all_matching(
            user.id,
            character.id,
            LivePlatform.TIKTOK_LIVE,
            LiveEventType.GIFT,
            "rose",
        )
    ] == [high_trigger.id, low_trigger.id]
    assert (
        await triggers.find_all_matching(
            user.id,
            character.id,
            LivePlatform.TIKTOK_LIVE,
            LiveEventType.GIFT,
            "unknown",
        )
        == []
    )
    assert (
        await triggers.find_all_matching(
            other.id,
            character.id,
            LivePlatform.TIKTOK_LIVE,
            LiveEventType.FOLLOW,
            "follow",
        )
        == []
    )
    assert [
        item.id
        for item in await triggers.find_all_matching(
            user.id,
            character.id,
            LivePlatform.TIKTOK_LIVE,
            LiveEventType.FOLLOW,
            "follow",
        )
    ] == [follow_trigger.id]
    assert [
        item.id
        for item in await triggers.find_all_matching(
            user.id,
            character.id,
            LivePlatform.YOUTUBE,
            LiveEventType.PAID_FOLLOW,
            "membership",
        )
    ] == [paid_trigger.id]

    assert {item.id for item in await triggers.list_by_character(character.id)} == {
        low_trigger.id,
        high_trigger.id,
        follow_trigger.id,
        paid_trigger.id,
    }
    assert {item.id for item in await triggers.list_by_user(user.id)} == {
        low_trigger.id,
        high_trigger.id,
        follow_trigger.id,
        paid_trigger.id,
    }
    assert await triggers.find_by_id_for_user(low_trigger.id, user.id) == low_trigger
    assert await triggers.find_by_id_for_user(low_trigger.id, other.id) is None

    with pytest.raises(NumberValidationError):
        LiveTriggerModel(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            platform=LivePlatform.YOUTUBE,
            event_type=LiveEventType.PAID_FOLLOW,
            event_key="membership",
            event_name="Bad ttl",
            line="Hello",
            queue_ttl_seconds=-1,
        )
    with pytest.raises(TextValidationError):
        LiveTriggerModel(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            platform=LivePlatform.YOUTUBE,
            event_type=LiveEventType.PAID_FOLLOW,
            event_key="   ",
            event_name="Empty key",
            line="Hello",
        )


async def test_live_event_repository(db: DatabaseManager) -> None:
    user = await _create_user(db)
    other = await UserRepository(db).create(
        User(id=uuid7(), first_name="Bob", telegram_id=2002)
    )
    character = await _create_character(db, user.id)
    channel = await _create_channel(db, user.id)
    overlay = await _create_overlay(db, user.id, character.id, channel.id)
    events = LiveEventRepository(db)
    occurred_at = datetime.now(UTC)

    gift_event = await events.create(
        LiveEvent(
            id=uuid7(),
            overlay_id=overlay.id,
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            external_event_id="event-1",
            event_key="rose",
            event_name="Rose",
            occurred_at=occurred_at,
            actor_external_id="viewer-1",
            actor_username="mia",
            actor_display_name="Mia",
            quantity=3,
            coin_value=3,
        )
    )
    follow_event = await events.create(
        LiveEvent(
            id=uuid7(),
            overlay_id=overlay.id,
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.FOLLOW,
            external_event_id="event-2",
            event_key="follow",
            event_name="New follower",
            occurred_at=occurred_at + timedelta(seconds=1),
            actor_external_id="viewer-2",
            actor_username="leo",
        )
    )
    paid_event = await events.create(
        LiveEvent(
            id=uuid7(),
            overlay_id=overlay.id,
            platform=LivePlatform.YOUTUBE,
            event_type=LiveEventType.PAID_FOLLOW,
            external_event_id="event-3",
            event_key="membership",
            event_name="Membership",
            occurred_at=occurred_at + timedelta(seconds=2),
            actor_external_id="viewer-3",
            actor_username="nova",
            amount=Decimal("4.99"),
            currency="USD",
        )
    )

    assert await events.get_by_id(gift_event.id) == gift_event
    assert await events.find_by_external_event_id(overlay.id, "event-1") == gift_event
    assert await events.find_by_external_event_id(overlay.id, "missing") is None

    overlay_events = await events.list_by_overlay(overlay.id)
    assert {item.id for item in overlay_events} == {
        gift_event.id,
        follow_event.id,
        paid_event.id,
    }
    assert [
        item.id
        for item in await events.list_by_overlay(
            overlay.id, event_type=LiveEventType.PAID_FOLLOW
        )
    ] == [paid_event.id]
    assert (
        await events.list_by_overlay(overlay.id, status=LiveEventStatus.IGNORED) == []
    )
    assert [item.id for item in await events.list_by_user(user.id)] == [
        paid_event.id,
        follow_event.id,
        gift_event.id,
    ]
    assert await events.count_by_user(user.id) == 3
    assert await events.count_by_user(other.id) == 0
    assert await events.find_by_id_for_user(gift_event.id, user.id) == gift_event
    assert await events.find_by_id_for_user(gift_event.id, other.id) is None

    processed_at = datetime.now(UTC)
    assert (
        await events.transition_status(
            gift_event.id,
            allowed_from=(LiveEventStatus.RECEIVED, LiveEventStatus.QUEUED),
            to_status=LiveEventStatus.QUEUED,
            processed_at=processed_at,
        )
        is True
    )
    updated = await events.get_by_id(gift_event.id)
    assert updated is not None
    assert updated.status is LiveEventStatus.QUEUED
    assert updated.processed_at == processed_at
    assert (
        await events.transition_status(
            gift_event.id,
            allowed_from=(LiveEventStatus.RECEIVED,),
            to_status=LiveEventStatus.FAILED,
        )
        is False
    )

    old_event = await events.create(
        LiveEvent(
            id=uuid7(),
            overlay_id=overlay.id,
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.FOLLOW,
            event_key="follow",
            event_name="Old",
            occurred_at=occurred_at - timedelta(days=10),
        )
    )
    assert (
        await events.delete_older_than(occurred_at - timedelta(days=7), limit=10) == 1
    )
    assert await events.get_by_id(old_event.id) is None
    assert await events.get_by_id(gift_event.id) is not None

    with pytest.raises(NumberValidationError):
        LiveEventModel(
            id=uuid7(),
            overlay_id=overlay.id,
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            event_key="rose",
            event_name="Rose",
            occurred_at=occurred_at,
            quantity=0,
        )
    with pytest.raises(NumberValidationError):
        LiveEventModel(
            id=uuid7(),
            overlay_id=overlay.id,
            platform=LivePlatform.YOUTUBE,
            event_type=LiveEventType.PAID_FOLLOW,
            event_key="membership",
            event_name="Membership",
            occurred_at=occurred_at,
            amount=Decimal("-1"),
        )
    with pytest.raises(TextValidationError):
        LiveEventModel(
            id=uuid7(),
            overlay_id=overlay.id,
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.FOLLOW,
            event_key="   ",
            event_name="Follow",
            occurred_at=occurred_at,
        )


async def test_overlay_action_repository_queue_and_maintenance(
    db: DatabaseManager,
) -> None:
    user = await _create_user(db)
    character = await _create_character(db, user.id)
    channel = await _create_channel(db, user.id)
    overlay = await _create_overlay(db, user.id, character.id, channel.id)
    animation = await AnimationRepository(db).create(
        Animation(
            id=uuid7(),
            character_id=character.id,
            name="Wave",
            file_url="https://cdn.example/wave.glb",
        )
    )
    trigger = await LiveTriggerRepository(db).create(
        LiveTrigger(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            event_key="rose",
            event_name="Rose",
            line="Hi",
        )
    )
    event = await LiveEventRepository(db).create(
        LiveEvent(
            id=uuid7(),
            overlay_id=overlay.id,
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            event_key="rose",
            event_name="Rose",
            occurred_at=datetime.now(UTC),
        )
    )
    actions = OverlayActionRepository(db)
    now = datetime.now(UTC)
    low = await actions.create(
        OverlayAction(
            id=uuid7(),
            overlay_id=overlay.id,
            event_id=event.id,
            trigger_id=trigger.id,
            animation_id=animation.id,
            line=None,
            priority=1,
        )
    )
    high = await actions.create(
        OverlayAction(
            id=uuid7(),
            overlay_id=overlay.id,
            event_id=event.id,
            trigger_id=trigger.id,
            animation_id=None,
            line="High",
            priority=10,
        )
    )
    expiring = await actions.create(
        OverlayAction(
            id=uuid7(),
            overlay_id=overlay.id,
            event_id=event.id,
            trigger_id=trigger.id,
            animation_id=None,
            line="Expired",
            priority=20,
            created_at=now - timedelta(seconds=10),
            expires_at=now - timedelta(seconds=1),
        )
    )

    assert await actions.expire_overdue(now, overlay_id=overlay.id) == 1
    expired = await actions.get_by_id(expiring.id)
    assert expired is not None
    assert expired.status is OverlayActionStatus.EXPIRED
    next_action = await actions.get_next_queued(overlay.id, now)
    assert next_action is not None
    assert next_action.id == high.id

    assert await actions.mark_played(high.id, overlay.id, now) is True
    assert await actions.mark_played(high.id, overlay.id, now) is False
    played = await actions.get_by_id(high.id)
    assert played is not None
    assert played.status is OverlayActionStatus.PLAYED
    assert played.played_at == now
    next_action = await actions.get_next_queued(overlay.id, now)
    assert next_action is not None
    assert next_action.id == low.id

    assert await actions.delete_terminal_before(now + timedelta(hours=25)) == 2
    assert await actions.get_by_id(high.id) is None
    assert await actions.get_by_id(expiring.id) is None
    assert await actions.get_by_id(low.id) is not None

    with pytest.raises(TextValidationError):
        OverlayActionModel(
            id=uuid7(),
            overlay_id=overlay.id,
            event_id=event.id,
            trigger_id=trigger.id,
            animation_id=None,
            line="x" * 501,
        )


async def test_live_event_repository_maps_integrity_error() -> None:
    from unittest.mock import AsyncMock, MagicMock

    from sqlalchemy.exc import IntegrityError, SQLAlchemyError

    from adapters.database.repositories import LiveEventRepository
    from domain.entities import LiveEvent
    from domain.enums import LiveEventType, LivePlatform
    from domain.exceptions import DatabaseError, DuplicateLiveEventError

    def make_event() -> LiveEvent:
        return LiveEvent(
            id=uuid7(),
            overlay_id=uuid7(),
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            event_key="rose",
            event_name="Rose",
            occurred_at=datetime.now(UTC),
            external_event_id=f"ext-{uuid7()}",
        )

    db = MagicMock()
    orig = Exception("unique")
    orig.sqlstate = "23505"  # type: ignore[attr-defined]
    db.flush = AsyncMock(side_effect=IntegrityError("INSERT", {}, orig))
    repository = LiveEventRepository(db)
    with pytest.raises(DuplicateLiveEventError):
        await repository.create(make_event())
    db.flush = AsyncMock(side_effect=SQLAlchemyError("boom"))
    with pytest.raises(DatabaseError):
        await repository.create(make_event())
