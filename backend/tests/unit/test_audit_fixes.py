import secrets
from datetime import UTC, datetime
from uuid import uuid7

import pytest
from sqlalchemy.exc import IntegrityError

from adapters.database import DatabaseManager
from adapters.database.repositories import (
    AnimationRepository,
    CharacterRepository,
    GenerationRepository,
    LiveChannelRepository,
    LiveEventRepository,
    LiveTriggerRepository,
    OverlayRepository,
    PaymentRepository,
    StreamSessionRepository,
    TransactionRepository,
    UserRepository,
    WalletRepository,
)
from domain.entities import (
    Animation,
    Character,
    Generation,
    LiveChannel,
    LiveEvent,
    LiveTrigger,
    Overlay,
    Payment,
    StreamSession,
    User,
    Wallet,
)
from domain.enums import (
    GenerationType,
    LiveEventType,
    LivePlatform,
)
from domain.exceptions import DatabaseError


async def _user(db: DatabaseManager, telegram_id: int = 1001) -> User:
    return await UserRepository(db).create(
        User(id=uuid7(), first_name="Alice", telegram_id=telegram_id)
    )


async def _character(db: DatabaseManager, user_id) -> Character:
    return await CharacterRepository(db).create(
        Character(
            id=uuid7(),
            user_id=user_id,
            name="Hero",
            model_url="https://cdn.example/model.glb",
        )
    )


async def test_top_up_transaction_per_payment_is_unique(
    db: DatabaseManager,
) -> None:
    user = await _user(db)
    wallets = WalletRepository(db)
    await wallets.create(Wallet(id=uuid7(), user_id=user.id))
    payment = await PaymentRepository(db).create(
        Payment(
            id=uuid7(),
            user_id=user.id,
            credits=100,
            stars_amount=150,
            payload="payload-top-up",
        )
    )

    await wallets.credit(user.id, 100, payment_id=payment.id)

    with pytest.raises(DatabaseError):
        await wallets.credit(user.id, 100, payment_id=payment.id)


async def test_transaction_links_generation(db: DatabaseManager) -> None:
    user = await _user(db)
    wallets = WalletRepository(db)
    await wallets.create(Wallet(id=uuid7(), user_id=user.id))
    generation = await GenerationRepository(db).create(
        Generation(
            id=uuid7(),
            user_id=user.id,
            type=GenerationType.CHARACTER,
            credits_spent=20,
        )
    )
    await wallets.credit(user.id, 100)

    spend = await wallets.debit(
        user.id,
        20,
        generation_id=generation.id,
        description="Character generation",
    )
    assert spend.generation_id == generation.id

    transactions = TransactionRepository(db)
    by_wallet = await transactions.list_by_wallet(spend.wallet_id)
    assert any(item.generation_id == generation.id for item in by_wallet)

    assert await GenerationRepository(db).delete(generation.id) is True
    remaining = await transactions.get_by_id(spend.id)
    assert remaining is not None
    assert remaining.generation_id is None


async def test_unique_live_channel_constraint(db: DatabaseManager) -> None:
    user = await _user(db)
    channels = LiveChannelRepository(db)
    await channels.create(
        LiveChannel(
            id=uuid7(),
            user_id=user.id,
            platform=LivePlatform.TIKTOK_LIVE,
            external_channel_id="channel-1",
        )
    )

    with pytest.raises(DatabaseError):
        await channels.create(
            LiveChannel(
                id=uuid7(),
                user_id=user.id,
                platform=LivePlatform.TIKTOK_LIVE,
                external_channel_id="channel-1",
            )
        )


async def test_unique_live_trigger_constraint(db: DatabaseManager) -> None:
    user = await _user(db)
    character = await _character(db, user.id)
    triggers = LiveTriggerRepository(db)
    trigger_data = {
        "user_id": user.id,
        "character_id": character.id,
        "platform": LivePlatform.TIKTOK_LIVE,
        "event_type": LiveEventType.GIFT,
        "event_key": "rose",
        "event_name": "Rose",
        "line": "Aww!",
    }
    await triggers.create(LiveTrigger(id=uuid7(), **trigger_data))

    with pytest.raises(DatabaseError):
        await triggers.create(LiveTrigger(id=uuid7(), **trigger_data))


async def test_unique_live_event_constraint(db: DatabaseManager) -> None:
    user = await _user(db)
    character = await _character(db, user.id)
    channel = await LiveChannelRepository(db).create(
        LiveChannel(
            id=uuid7(),
            user_id=user.id,
            platform=LivePlatform.TIKTOK_LIVE,
            external_channel_id="channel-1",
        )
    )
    overlay = await OverlayRepository(db).create(
        Overlay(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            token=secrets.token_urlsafe(32),
        )
    )
    session = await StreamSessionRepository(db).create(
        StreamSession(
            id=uuid7(),
            user_id=user.id,
            channel_id=channel.id,
            overlay_id=overlay.id,
            character_id=character.id,
            platform=LivePlatform.TIKTOK_LIVE,
        )
    )
    events = LiveEventRepository(db)
    event_data = {
        "session_id": session.id,
        "platform": LivePlatform.TIKTOK_LIVE,
        "event_type": LiveEventType.GIFT,
        "external_event_id": "event-1",
        "event_key": "rose",
        "event_name": "Rose",
        "occurred_at": datetime.now(UTC),
    }
    await events.create(LiveEvent(id=uuid7(), **event_data))

    with pytest.raises(DatabaseError):
        await events.create(LiveEvent(id=uuid7(), **event_data))


async def test_delete_character_cascades_live_data(db: DatabaseManager) -> None:
    user = await _user(db)
    character = await _character(db, user.id)
    animation = await AnimationRepository(db).create(
        Animation(
            id=uuid7(),
            character_id=character.id,
            name="Wave",
            file_url="https://cdn.example/wave.glb",
        )
    )
    channel = await LiveChannelRepository(db).create(
        LiveChannel(
            id=uuid7(),
            user_id=user.id,
            platform=LivePlatform.TIKTOK_LIVE,
            external_channel_id="channel-1",
        )
    )
    overlay = await OverlayRepository(db).create(
        Overlay(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            token=secrets.token_urlsafe(32),
        )
    )
    session = await StreamSessionRepository(db).create(
        StreamSession(
            id=uuid7(),
            user_id=user.id,
            channel_id=channel.id,
            overlay_id=overlay.id,
            character_id=character.id,
            platform=LivePlatform.TIKTOK_LIVE,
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
            animation_id=animation.id,
            line="Aww!",
        )
    )
    event = await LiveEventRepository(db).create(
        LiveEvent(
            id=uuid7(),
            session_id=session.id,
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            external_event_id="event-1",
            event_key="rose",
            event_name="Rose",
            occurred_at=datetime.now(UTC),
            trigger_id=trigger.id,
        )
    )

    assert await CharacterRepository(db).delete(character.id) is True
    assert await AnimationRepository(db).get_by_id(animation.id) is None
    assert await OverlayRepository(db).get_by_id(overlay.id) is None
    assert await StreamSessionRepository(db).get_by_id(session.id) is None
    assert await LiveTriggerRepository(db).get_by_id(trigger.id) is None
    assert await LiveEventRepository(db).get_by_id(event.id) is None
    assert await LiveChannelRepository(db).get_by_id(channel.id) == channel


async def test_delete_animation_cascades_trigger_and_keeps_event(
    db: DatabaseManager,
) -> None:
    user = await _user(db)
    character = await _character(db, user.id)
    animation = await AnimationRepository(db).create(
        Animation(
            id=uuid7(),
            character_id=character.id,
            name="Wave",
            file_url="https://cdn.example/wave.glb",
        )
    )
    channel = await LiveChannelRepository(db).create(
        LiveChannel(
            id=uuid7(),
            user_id=user.id,
            platform=LivePlatform.TIKTOK_LIVE,
            external_channel_id="channel-1",
        )
    )
    overlay = await OverlayRepository(db).create(
        Overlay(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            token=secrets.token_urlsafe(32),
        )
    )
    session = await StreamSessionRepository(db).create(
        StreamSession(
            id=uuid7(),
            user_id=user.id,
            channel_id=channel.id,
            overlay_id=overlay.id,
            character_id=character.id,
            platform=LivePlatform.TIKTOK_LIVE,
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
            animation_id=animation.id,
        )
    )
    event = await LiveEventRepository(db).create(
        LiveEvent(
            id=uuid7(),
            session_id=session.id,
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            external_event_id="event-1",
            event_key="rose",
            event_name="Rose",
            occurred_at=datetime.now(UTC),
            trigger_id=trigger.id,
        )
    )

    assert await AnimationRepository(db).delete(animation.id) is True
    assert await LiveTriggerRepository(db).get_by_id(trigger.id) is None
    surviving_event = await LiveEventRepository(db).get_by_id(event.id)
    assert surviving_event is not None
    assert surviving_event.trigger_id is None


async def test_only_one_pending_payment_per_user(
    db: DatabaseManager,
) -> None:
    user = await _user(db, telegram_id=1002)
    payments = PaymentRepository(db)
    await payments.create(
        Payment(
            id=uuid7(),
            user_id=user.id,
            credits=100,
            stars_amount=100,
            payload="pending-1",
        )
    )

    with pytest.raises(DatabaseError) as exc_info:
        await payments.create(
            Payment(
                id=uuid7(),
                user_id=user.id,
                credits=50,
                stars_amount=50,
                payload="pending-2",
            )
        )
    assert isinstance(exc_info.value.cause, IntegrityError)
