import secrets
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from uuid import uuid7

import pytest

from adapters.database import DatabaseManager
from adapters.database.repositories import (
    AnimationRepository,
    CharacterRepository,
    GenerationRepository,
    LiveChannelRepository,
    LiveEventRepository,
    LiveTriggerRepository,
    OverlayActionRepository,
    OverlayRepository,
    PaymentRepository,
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
    OverlayAction,
    Payment,
    User,
    Wallet,
)
from domain.enums import (
    GenerationType,
    LiveEventType,
    LivePlatform,
)
from domain.exceptions import (
    DatabaseError,
    DuplicateLiveEventError,
    PendingInvoiceExistsError,
)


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


async def test_multiple_live_triggers_can_match_same_event(
    db: DatabaseManager,
) -> None:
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
    first = await triggers.create(LiveTrigger(id=uuid7(), **trigger_data))
    second = await triggers.create(
        LiveTrigger(id=uuid7(), **{**trigger_data, "priority": 10})
    )
    matching = await triggers.find_all_matching(
        user.id,
        character.id,
        LivePlatform.TIKTOK_LIVE,
        LiveEventType.GIFT,
        "rose",
    )
    assert [item.id for item in matching] == [second.id, first.id]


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
            channel_id=channel.id,
            token=secrets.token_urlsafe(32),
        )
    )
    events = LiveEventRepository(db)
    event_data = {
        "overlay_id": overlay.id,
        "platform": LivePlatform.TIKTOK_LIVE,
        "event_type": LiveEventType.GIFT,
        "external_event_id": "event-1",
        "event_key": "rose",
        "event_name": "Rose",
        "occurred_at": datetime.now(UTC),
    }
    await events.create(LiveEvent(id=uuid7(), **event_data))

    with pytest.raises(DuplicateLiveEventError):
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
            channel_id=channel.id,
            token=secrets.token_urlsafe(32),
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
            overlay_id=overlay.id,
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            external_event_id="event-1",
            event_key="rose",
            event_name="Rose",
            occurred_at=datetime.now(UTC),
        )
    )

    assert await CharacterRepository(db).delete(character.id) is True
    assert await AnimationRepository(db).get_by_id(animation.id) is None
    assert await OverlayRepository(db).get_by_id(overlay.id) is None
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
            channel_id=channel.id,
            token=secrets.token_urlsafe(32),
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
            overlay_id=overlay.id,
            platform=LivePlatform.TIKTOK_LIVE,
            event_type=LiveEventType.GIFT,
            external_event_id="event-1",
            event_key="rose",
            event_name="Rose",
            occurred_at=datetime.now(UTC),
        )
    )

    assert await AnimationRepository(db).delete(animation.id) is True
    assert await LiveTriggerRepository(db).get_by_id(trigger.id) is None
    surviving_event = await LiveEventRepository(db).get_by_id(event.id)
    assert surviving_event is not None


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

    with pytest.raises(PendingInvoiceExistsError) as exc_info:
        await payments.create(
            Payment(
                id=uuid7(),
                user_id=user.id,
                credits=50,
                stars_amount=50,
                payload="pending-2",
            )
        )
    assert isinstance(exc_info.value.__cause__, DatabaseError)


async def test_live_event_rejects_mismatched_amount_currency(
    db: DatabaseManager,
) -> None:
    user = await _user(db, telegram_id=1003)
    character = await _character(db, user.id)
    channel = await LiveChannelRepository(db).create(
        LiveChannel(
            id=uuid7(),
            user_id=user.id,
            platform=LivePlatform.TIKTOK_LIVE,
            external_channel_id="channel-amount",
        )
    )
    overlay = await OverlayRepository(db).create(
        Overlay(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            channel_id=channel.id,
            token=secrets.token_urlsafe(32),
        )
    )
    with pytest.raises(DatabaseError):
        await LiveEventRepository(db).create(
            LiveEvent(
                id=uuid7(),
                overlay_id=overlay.id,
                platform=LivePlatform.TIKTOK_LIVE,
                event_type=LiveEventType.GIFT,
                event_key="rose",
                event_name="Rose",
                occurred_at=datetime.now(UTC),
                amount=Decimal("1.00"),
            )
        )


async def test_overlay_action_rejects_expired_before_created(
    db: DatabaseManager,
) -> None:
    user = await _user(db, telegram_id=1004)
    character = await _character(db, user.id)
    channel = await LiveChannelRepository(db).create(
        LiveChannel(
            id=uuid7(),
            user_id=user.id,
            platform=LivePlatform.TIKTOK_LIVE,
            external_channel_id="channel-action",
        )
    )
    overlay = await OverlayRepository(db).create(
        Overlay(
            id=uuid7(),
            user_id=user.id,
            character_id=character.id,
            channel_id=channel.id,
            token=secrets.token_urlsafe(32),
        )
    )
    now = datetime.now(UTC)
    with pytest.raises(DatabaseError):
        await OverlayActionRepository(db).create(
            OverlayAction(
                id=uuid7(),
                overlay_id=overlay.id,
                event_id=None,
                trigger_id=None,
                animation_id=None,
                line="Oops",
                created_at=now,
                expires_at=now - timedelta(seconds=1),
            )
        )
