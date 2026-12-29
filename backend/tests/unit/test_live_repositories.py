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
    OverlayModel,
)
from adapters.database.repositories import (
    AnimationRepository,
    CharacterRepository,
    LiveChannelRepository,
    LiveEventRepository,
    LiveTriggerRepository,
    OverlayRepository,
    StreamSessionRepository,
    UserRepository,
)
from domain.entities import (
    Animation,
    Character,
    LiveChannel,
    LiveEvent,
    LiveTrigger,
    Overlay,
    StreamSession,
    User,
)
from domain.enums import (
    LiveEventStatus,
    LiveEventType,
    LivePlatform,
    StreamStatus,
)
from domain.exceptions import (
    NumberValidationError,
    TextValidationError,
    URLValidationError,
)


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
    db: DatabaseManager, user_id, character_id
) -> Overlay:
    return await OverlayRepository(db).create(
        Overlay(
            id=uuid7(),
            user_id=user_id,
            character_id=character_id,
            token=secrets.token_urlsafe(32),
        )
    )


async def _create_session(
    db: DatabaseManager,
    user_id,
    channel_id,
    overlay_id,
    character_id,
    *,
    platform: LivePlatform = LivePlatform.TIKTOK_LIVE,
    external_stream_id: str = "stream-1",
) -> StreamSession:
    return await StreamSessionRepository(db).create(
        StreamSession(
            id=uuid7(),
            user_id=user_id,
            channel_id=channel_id,
            overlay_id=overlay_id,
            character_id=character_id,
            platform=platform,
            external_stream_id=external_stream_id,
            title="Live stream",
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
        await channels.find_by_external_id(
            LivePlatform.TIKTOK_LIVE, "channel-1"
        )
        == channel
    )
    assert (
        await channels.find_by_external_id(LivePlatform.YOUTUBE, "channel-1")
        is None
    )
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
    overlays = OverlayRepository(db)
    overlay = await _create_overlay(db, user.id, character.id)

    assert await overlays.find_by_token(overlay.token) == overlay
    assert await overlays.find_by_token("missing-token") is None
    assert await overlays.find_by_id_for_user(overlay.id, user.id) == overlay
    assert await overlays.find_by_id_for_user(overlay.id, other.id) is None
    assert [item.id for item in await overlays.list_by_user(user.id)] == [overlay.id]

    with pytest.raises(TextValidationError):
        OverlayModel(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            token="too-short",
        )


async def test_stream_session_repository(db: DatabaseManager) -> None:
    user = await _create_user(db)
    character = await _create_character(db, user.id)
    channel = await _create_channel(db, user.id)
    overlay = await _create_overlay(db, user.id, character.id)
    sessions = StreamSessionRepository(db)
    session = await _create_session(
        db, user.id, channel.id, overlay.id, character.id
    )

    assert await sessions.find_by_external_stream_id(
        LivePlatform.TIKTOK_LIVE, "stream-1"
    ) == session
    assert await sessions.find_by_external_stream_id(
        LivePlatform.YOUTUBE, "stream-1"
    ) is None
    assert await sessions.find_active_for_overlay(overlay.id) is None
    assert [item.id for item in await sessions.list_by_user(user.id)] == [
        session.id
    ]
    assert await sessions.list_by_user(user.id, status=StreamStatus.LIVE) == []

    started_at = datetime.now(UTC)
    live_session = await sessions.update_status(
        session.id, StreamStatus.LIVE, started_at=started_at
    )
    assert live_session is not None
    assert live_session.status is StreamStatus.LIVE
    assert live_session.started_at == started_at
    assert await sessions.find_active_for_overlay(overlay.id) == live_session

    ended_at = started_at + timedelta(minutes=30)
    ended_session = await sessions.update_status(
        session.id, StreamStatus.ENDED, ended_at=ended_at
    )
    assert ended_session is not None
    assert ended_session.status is StreamStatus.ENDED
    assert await sessions.find_active_for_overlay(overlay.id) is None
    assert [
        item.id
        for item in await sessions.list_by_user(user.id, status=StreamStatus.ENDED)
    ] == [session.id]
    assert await sessions.update_status(uuid7(), StreamStatus.LIVE) is None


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

    gift_trigger = await triggers.create(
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
            cooldown_seconds=5,
            priority=10,
        )
    )
    subscription_trigger = await triggers.create(
        LiveTrigger(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            platform=LivePlatform.YOUTUBE,
            event_type=LiveEventType.SUBSCRIPTION,
            event_key="default",
            event_name="New subscriber",
            line="Welcome to the stream!",
        )
    )
    paid_trigger = await triggers.create(
        LiveTrigger(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            platform=LivePlatform.YOUTUBE,
            event_type=LiveEventType.PAID_SUBSCRIPTION,
            event_key="tier-1",
            event_name="Membership Tier 1",
            animation_id=animation.id,
        )
    )

    assert (
        await triggers.find_matching(
            character.id,
            LivePlatform.TIKTOK_LIVE,
            LiveEventType.GIFT,
            "rose",
        )
        == gift_trigger
    )
    assert (
        await triggers.find_matching(
            character.id,
            LivePlatform.TIKTOK_LIVE,
            LiveEventType.GIFT,
            "unknown",
        )
        is None
    )
    assert (
        await triggers.find_matching(
            character.id,
            LivePlatform.YOUTUBE,
            LiveEventType.SUBSCRIPTION,
            "default",
        )
        == subscription_trigger
    )
    assert (
        await triggers.find_matching(
            character.id,
            LivePlatform.YOUTUBE,
            LiveEventType.PAID_SUBSCRIPTION,
            "tier-1",
        )
        == paid_trigger
    )

    assert {item.id for item in await triggers.list_by_character(character.id)} == {
        gift_trigger.id,
        subscription_trigger.id,
        paid_trigger.id,
    }
    assert {item.id for item in await triggers.list_by_user(user.id)} == {
        gift_trigger.id,
        subscription_trigger.id,
        paid_trigger.id,
    }
    assert await triggers.find_by_id_for_user(gift_trigger.id, user.id) == gift_trigger
    assert await triggers.find_by_id_for_user(gift_trigger.id, other.id) is None

    with pytest.raises(NumberValidationError):
        LiveTriggerModel(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            platform=LivePlatform.YOUTUBE,
            event_type=LiveEventType.SUBSCRIPTION,
            event_key="default",
            event_name="Bad cooldown",
            line="Hello",
            cooldown_seconds=-1,
        )
    with pytest.raises(TextValidationError):
        LiveTriggerModel(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            platform=LivePlatform.YOUTUBE,
            event_type=LiveEventType.SUBSCRIPTION,
            event_key="   ",
            event_name="Empty key",
            line="Hello",
        )


async def test_live_event_repository(db: DatabaseManager) -> None:
    user = await _create_user(db)
    character = await _create_character(db, user.id)
    channel = await _create_channel(db, user.id)
    overlay = await _create_overlay(db, user.id, character.id)
    session = await _create_session(
        db, user.id, channel.id, overlay.id, character.id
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
            line="Aww, a rose for me?",
        )
    )
    events = LiveEventRepository(db)
    occurred_at = datetime.now(UTC)

    gift_event = await events.create(
        LiveEvent(
            id=uuid7(),
            session_id=session.id,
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
            trigger_id=trigger.id,
        )
    )
    subscription_event = await events.create(
        LiveEvent(
            id=uuid7(),
            session_id=session.id,
            platform=LivePlatform.YOUTUBE,
            event_type=LiveEventType.SUBSCRIPTION,
            external_event_id="event-2",
            event_key="default",
            event_name="New subscriber",
            occurred_at=occurred_at + timedelta(seconds=1),
            actor_external_id="viewer-2",
            actor_username="leo",
        )
    )
    paid_event = await events.create(
        LiveEvent(
            id=uuid7(),
            session_id=session.id,
            platform=LivePlatform.YOUTUBE,
            event_type=LiveEventType.PAID_SUBSCRIPTION,
            external_event_id="event-3",
            event_key="tier-1",
            event_name="Membership Tier 1",
            occurred_at=occurred_at + timedelta(seconds=2),
            actor_external_id="viewer-3",
            actor_username="nova",
            amount=Decimal("4.99"),
            currency="USD",
        )
    )

    assert await events.get_by_id(gift_event.id) == gift_event
    assert (
        await events.find_by_external_event_id(session.id, "event-1") == gift_event
    )
    assert await events.find_by_external_event_id(session.id, "missing") is None

    session_events = await events.list_by_session(session.id)
    assert {item.id for item in session_events} == {
        gift_event.id,
        subscription_event.id,
        paid_event.id,
    }
    assert [
        item.id
        for item in await events.list_by_session(
            session.id, event_type=LiveEventType.PAID_SUBSCRIPTION
        )
    ] == [paid_event.id]
    assert await events.list_by_session(
        session.id, status=LiveEventStatus.PLAYED
    ) == []

    processed_at = datetime.now(UTC)
    assert (
        await events.transition_status(
            gift_event.id,
            allowed_from=(LiveEventStatus.RECEIVED, LiveEventStatus.QUEUED),
            to_status=LiveEventStatus.PLAYED,
            processed_at=processed_at,
        )
        is True
    )
    updated = await events.get_by_id(gift_event.id)
    assert updated is not None
    assert updated.status is LiveEventStatus.PLAYED
    assert updated.processed_at == processed_at
    assert (
        await events.transition_status(
            gift_event.id,
            allowed_from=(LiveEventStatus.RECEIVED, LiveEventStatus.QUEUED),
            to_status=LiveEventStatus.FAILED,
        )
        is False
    )
    still_played = await events.get_by_id(gift_event.id)
    assert still_played is not None
    assert still_played.status is LiveEventStatus.PLAYED
    assert (
        await events.transition_status(
            uuid7(),
            allowed_from=(LiveEventStatus.RECEIVED,),
            to_status=LiveEventStatus.FAILED,
        )
        is False
    )

    assert await events.set_trigger(subscription_event.id, trigger.id) is True
    linked = await events.get_by_id(subscription_event.id)
    assert linked is not None
    assert linked.trigger_id == trigger.id
    assert await events.set_trigger(subscription_event.id, None) is True
    unlinked = await events.get_by_id(subscription_event.id)
    assert unlinked is not None
    assert unlinked.trigger_id is None

    with pytest.raises(NumberValidationError):
        LiveEventModel(
            id=uuid7(),
            session_id=session.id,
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
            session_id=session.id,
            platform=LivePlatform.YOUTUBE,
            event_type=LiveEventType.PAID_SUBSCRIPTION,
            event_key="tier-1",
            event_name="Tier 1",
            occurred_at=occurred_at,
            amount=Decimal("-1"),
        )
    with pytest.raises(TextValidationError):
        LiveEventModel(
            id=uuid7(),
            session_id=session.id,
            platform=LivePlatform.YOUTUBE,
            event_type=LiveEventType.SUBSCRIPTION,
            event_key="   ",
            event_name="New subscriber",
            occurred_at=occurred_at,
        )
