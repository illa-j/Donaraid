from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid7

import httpx
from sqlalchemy import select

from adapters.api.main import API_PREFIX
from adapters.database import DatabaseManager
from adapters.database.models import (
    AdminRefreshTokenModel,
    LiveEventModel,
    OverlayActionModel,
    UserRefreshTokenModel,
)
from adapters.database.repositories import (
    AdminRefreshTokenRepository,
    LiveEventRepository,
    OverlayActionRepository,
    UserRefreshTokenRepository,
)
from domain.entities import LiveEvent, OverlayAction
from domain.enums import (
    LiveEventType,
    LivePlatform,
    OverlayActionStatus,
)
from domain.services import MaintenanceService, OverlayActionService


async def test_ingest_creates_ordered_actions_and_rotates_token(
    client: httpx.AsyncClient,
    db: DatabaseManager,
    login_user,
    create_character,
    create_animation,
) -> None:
    cookies, _user_id = await login_user(8901, "Alice")
    bob_cookies, _bob_id = await login_user(8903, "Bob")
    character = await create_character(cookies, name="Hero")
    animation = await create_animation(cookies, character["id"])
    channel_response = await client.post(
        f"{API_PREFIX}/users/me/live-channels",
        cookies=cookies,
        json={"platform": "tiktok_live", "external_channel_id": "alice-live"},
    )
    assert channel_response.status_code == 201
    channel = channel_response.json()
    overlay_response = await client.post(
        f"{API_PREFIX}/users/me/overlays",
        cookies=cookies,
        json={
            "character_id": character["id"],
            "channel_id": channel["id"],
        },
    )
    assert overlay_response.status_code == 201
    overlay = overlay_response.json()
    token = overlay["ingest_token"]
    assert token

    low_trigger = await client.post(
        f"{API_PREFIX}/users/me/live-triggers",
        cookies=cookies,
        json={
            "character_id": character["id"],
            "platform": "tiktok_live",
            "event_type": "gift",
            "event_key": " ROSE ",
            "event_name": "Rose low",
            "line": "Low priority",
            "priority": 1,
            "queue_ttl_seconds": 0,
        },
    )
    assert low_trigger.status_code == 201, low_trigger.text
    assert low_trigger.json()["event_key"] == "rose"
    high_trigger = await client.post(
        f"{API_PREFIX}/users/me/live-triggers",
        cookies=cookies,
        json={
            "character_id": character["id"],
            "platform": "tiktok_live",
            "event_type": "gift",
            "event_key": "rose",
            "event_name": "Rose high",
            "animation_id": animation["id"],
            "priority": 10,
            "queue_ttl_seconds": 60,
        },
    )
    assert high_trigger.status_code == 201, high_trigger.text
    follow_trigger = await client.post(
        f"{API_PREFIX}/users/me/live-triggers",
        cookies=cookies,
        json={
            "character_id": character["id"],
            "platform": "tiktok_live",
            "event_type": "follow",
            "event_key": "follow",
            "event_name": "Follow",
            "line": "Welcome!",
        },
    )
    assert follow_trigger.status_code == 201

    ingested = await client.post(
        f"{API_PREFIX}/live/ingest",
        headers={"X-Ingest-Token": token},
        json={
            "event_id": "gift-1",
            "type": "gift",
            "event_key": "rose",
            "actor_username": "viewer",
        },
    )
    assert ingested.status_code == 202, ingested.text
    assert ingested.json()["actions_created"] == 2
    assert ingested.json()["status"] == "queued"

    action_service = OverlayActionService(OverlayActionRepository(db), db)
    first = await action_service.next_action(UUID(overlay["id"]))
    assert first is not None
    assert first.trigger_id == UUID(high_trigger.json()["id"])
    assert first.animation_id == UUID(animation["id"])
    assert first.line is None
    assert first.priority == 10
    assert first.expires_at is not None
    assert await action_service.acknowledge(UUID(overlay["id"]), first.id) is True

    second = await action_service.next_action(UUID(overlay["id"]))
    assert second is not None
    assert second.trigger_id == UUID(low_trigger.json()["id"])
    assert second.line == "Low priority"
    assert second.expires_at is None
    assert await action_service.acknowledge(UUID(overlay["id"]), second.id) is True
    assert await action_service.next_action(UUID(overlay["id"])) is None

    unknown = await client.get(f"{API_PREFIX}/users/me/live-events", cookies=cookies)
    assert unknown.status_code == 200
    assert len(unknown.json()) == 1
    assert unknown.json()[0]["status"] == "queued"
    assert unknown.json()[0]["actor_username"] == "viewer"

    follow_event = await client.post(
        f"{API_PREFIX}/live/ingest",
        headers={"X-Ingest-Token": token},
        json={"type": "follow", "event_key": "FOLLOW"},
    )
    assert follow_event.status_code == 202
    assert follow_event.json()["actions_created"] == 1
    follow_action = await action_service.next_action(UUID(overlay["id"]))
    assert follow_action is not None
    assert follow_action.line == "Welcome!"

    foreign_rotate = await client.post(
        f"{API_PREFIX}/users/me/overlays/{overlay['id']}/rotate-ingest-token",
        cookies=bob_cookies,
    )
    assert foreign_rotate.status_code == 404
    foreign_test_event = await client.post(
        f"{API_PREFIX}/users/me/overlays/{overlay['id']}/test-event",
        cookies=bob_cookies,
        json={"type": "follow", "event_key": "follow"},
    )
    assert foreign_test_event.status_code == 404

    rotated = await client.post(
        f"{API_PREFIX}/users/me/overlays/{overlay['id']}/rotate-ingest-token",
        cookies=cookies,
    )
    assert rotated.status_code == 200, rotated.text
    new_token = rotated.json()["ingest_token"]
    assert new_token
    assert new_token != token
    old_token_attempt = await client.post(
        f"{API_PREFIX}/live/ingest",
        headers={"X-Ingest-Token": token},
        json={"type": "follow", "event_key": "follow"},
    )
    assert old_token_attempt.status_code == 401
    new_token_attempt = await client.post(
        f"{API_PREFIX}/live/ingest",
        headers={"X-Ingest-Token": new_token},
        json={"type": "follow", "event_key": "follow", "event_id": "follow-2"},
    )
    assert new_token_attempt.status_code == 202

    listing = await client.get(
        f"{API_PREFIX}/users/me/overlays/{overlay['id']}", cookies=cookies
    )
    assert listing.status_code == 200
    assert listing.json()["ingest_token"] is None


async def test_maintenance_cleanup_removes_expired_and_old_rows(
    client: httpx.AsyncClient,
    db: DatabaseManager,
    create_admin,
    login_user,
    create_character,
    create_live_setup,
) -> None:
    admin = await create_admin()
    cookies, user_id = await login_user(8902, "Alice")
    character = await create_character(cookies, name="Hero")
    _channel, overlay, trigger = await create_live_setup(cookies, character["id"])
    now = datetime.now(UTC)

    expired_user_token = UserRefreshTokenModel(
        user_id=UUID(user_id),
        expires_at=now - timedelta(hours=1),
        created_at=now - timedelta(hours=2),
    )
    expired_user_token.token = "expired-user-token"
    active_user_token = UserRefreshTokenModel(
        user_id=UUID(user_id),
        expires_at=now + timedelta(days=1),
        created_at=now,
    )
    active_user_token.token = "active-user-token"
    expired_admin_token = AdminRefreshTokenModel(
        admin_id=admin.id,
        expires_at=now - timedelta(hours=1),
        created_at=now - timedelta(hours=2),
    )
    expired_admin_token.token = "expired-admin-token"
    db.add(expired_user_token)
    db.add(active_user_token)
    db.add(expired_admin_token)
    await db.flush()

    events = LiveEventRepository(db)
    old_event = await events.create(
        LiveEvent(
            id=uuid7(),
            overlay_id=UUID(overlay["id"]),
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            event_key="rose",
            event_name="Old",
            occurred_at=now - timedelta(days=10),
        )
    )
    fresh_event = await events.create(
        LiveEvent(
            id=uuid7(),
            overlay_id=UUID(overlay["id"]),
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            event_key="rose",
            event_name="Fresh",
            occurred_at=now,
        )
    )
    actions = OverlayActionRepository(db)
    old_action = await actions.create(
        OverlayAction(
            id=uuid7(),
            overlay_id=UUID(overlay["id"]),
            event_id=old_event.id,
            trigger_id=UUID(trigger["id"]),
            animation_id=None,
            line="Old",
            expires_at=now - timedelta(minutes=1),
            created_at=now - timedelta(hours=25),
        )
    )
    fresh_action = await actions.create(
        OverlayAction(
            id=uuid7(),
            overlay_id=UUID(overlay["id"]),
            event_id=fresh_event.id,
            trigger_id=UUID(trigger["id"]),
            animation_id=None,
            line="Fresh",
            expires_at=now + timedelta(minutes=5),
            created_at=now,
        )
    )
    await db.flush()

    service = MaintenanceService(
        UserRefreshTokenRepository(db),
        AdminRefreshTokenRepository(db),
        actions,
        events,
        db,
    )
    assert await service.cleanup_refresh_tokens(now, batch_size=1) == 2
    assert await service.expire_and_cleanup_overlay_actions(
        now, retention_hours=24, batch_size=1
    ) == (1, 1)
    assert (
        await service.purge_old_live_events(now - timedelta(days=7), batch_size=1) == 1
    )

    user_tokens = UserRefreshTokenRepository(db)
    assert await user_tokens.find_by_token("expired-user-token") is None
    assert await user_tokens.find_by_token("active-user-token") is not None
    admin_tokens = AdminRefreshTokenRepository(db)
    assert await admin_tokens.find_by_token("expired-admin-token") is None

    session = db.db
    assert (
        await session.scalar(
            select(LiveEventModel).where(LiveEventModel.id == old_event.id)
        )
        is None
    )
    assert (
        await session.scalar(
            select(LiveEventModel).where(LiveEventModel.id == fresh_event.id)
        )
        is not None
    )
    assert (
        await session.scalar(
            select(OverlayActionModel).where(OverlayActionModel.id == old_action.id)
        )
        is None
    )
    remaining_action = await session.scalar(
        select(OverlayActionModel).where(OverlayActionModel.id == fresh_action.id)
    )
    assert remaining_action is not None
    assert remaining_action.status is OverlayActionStatus.QUEUED
