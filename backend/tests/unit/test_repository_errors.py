from datetime import UTC, datetime
from typing import cast
from uuid import uuid7

import pytest
from sqlalchemy.exc import SQLAlchemyError

from adapters.database import DatabaseManager
from adapters.database.repositories import (
    AdminRefreshTokenRepository,
    AdminRepository,
    AnimationRepository,
    CharacterRepository,
    CollectionRepository,
    GenerationRepository,
    LiveChannelRepository,
    LiveEventRepository,
    LiveTriggerRepository,
    OverlayActionRepository,
    OverlayRepository,
    PaymentRepository,
    TransactionRepository,
    UserRefreshTokenRepository,
    UserRepository,
    WalletRepository,
)
from domain.entities import Character
from domain.enums import (
    GenerationStatus,
    LiveEventStatus,
    LiveEventType,
    LivePlatform,
    PaymentStatus,
)
from domain.exceptions import DatabaseError


class BrokenDB:
    def add(self, *_args, **_kwargs) -> None:
        raise SQLAlchemyError("boom")

    async def flush(self) -> None:
        raise SQLAlchemyError("boom")

    async def scalar(self, *_args, **_kwargs):
        raise SQLAlchemyError("boom")

    async def scalars(self, *_args, **_kwargs):
        raise SQLAlchemyError("boom")

    async def execute(self, *_args, **_kwargs):
        raise SQLAlchemyError("boom")

    async def get(self, *_args, **_kwargs):
        raise SQLAlchemyError("boom")

    async def refresh(self, *_args, **_kwargs) -> None:
        raise SQLAlchemyError("boom")


async def _expect_db_error(awaitable) -> None:
    with pytest.raises(DatabaseError):
        await awaitable


async def test_crud_character_animation_repository_errors() -> None:
    db = cast(DatabaseManager, BrokenDB())
    user_id = uuid7()
    character_id = uuid7()
    base = CharacterRepository(db)
    character = Character(
        id=character_id,
        user_id=user_id,
        name="Hero",
        model_url="https://cdn.example/model.glb",
    )
    await _expect_db_error(base.create(character))
    await _expect_db_error(base.get_by_id(character_id))
    await _expect_db_error(base.list())
    await _expect_db_error(base.count())
    await _expect_db_error(base.update(character, name="New"))
    await _expect_db_error(base.delete(character_id))
    await _expect_db_error(base.list_by_user(user_id))
    await _expect_db_error(base.count_by_user(user_id))
    await _expect_db_error(base.list_public())
    await _expect_db_error(base.find_public_by_id(character_id))
    await _expect_db_error(base.find_by_id_for_user(character_id, user_id))

    animation = AnimationRepository(db)
    await _expect_db_error(animation.list_by_character(character_id))
    await _expect_db_error(animation.list_by_user(user_id))
    await _expect_db_error(animation.count_by_user(user_id))
    await _expect_db_error(animation.find_public_by_id(character_id))
    await _expect_db_error(animation.find_by_id_for_user(character_id, user_id))


async def test_collection_and_generation_repository_errors() -> None:
    db = cast(DatabaseManager, BrokenDB())
    user_id = uuid7()
    collection_id = uuid7()
    character_id = uuid7()
    generation_id = uuid7()
    collections = CollectionRepository(db)
    await _expect_db_error(collections.list_by_user(user_id))
    await _expect_db_error(collections.count_by_user(user_id))
    await _expect_db_error(collections.list_public())
    await _expect_db_error(collections.find_public_by_id(collection_id))
    await _expect_db_error(collections.find_by_id_for_user(collection_id, user_id))
    await _expect_db_error(collections.add_character(collection_id, character_id))
    await _expect_db_error(collections.remove_character(collection_id, character_id))
    await _expect_db_error(collections.list_characters(collection_id))
    await _expect_db_error(collections.list_public_characters(collection_id))
    await _expect_db_error(collections.list_character_ids(collection_id))
    await _expect_db_error(
        collections.replace_characters(collection_id, [character_id])
    )

    generations = GenerationRepository(db)
    await _expect_db_error(generations.find_by_id(generation_id))
    await _expect_db_error(generations.find_by_id(generation_id, for_update=True))
    await _expect_db_error(generations.find_by_id_for_user(generation_id, user_id))
    await _expect_db_error(generations.find_by_runpod_job_id("job-1"))
    await _expect_db_error(generations.list_by_user(user_id))
    await _expect_db_error(generations.count_by_user(user_id))
    await _expect_db_error(generations.list_active())
    await _expect_db_error(generations.claim_for_submit(generation_id))
    await _expect_db_error(
        generations.set_submitted(generation_id, "job-1", "endpoint-1")
    )
    await _expect_db_error(
        generations.finish(generation_id, GenerationStatus.COMPLETED)
    )
    await _expect_db_error(generations.list_stale_active(datetime.now(UTC)))


async def test_live_repository_errors() -> None:
    db = cast(DatabaseManager, BrokenDB())
    user_id = uuid7()
    character_id = uuid7()
    channel_id = uuid7()
    overlay_id = uuid7()
    event_id = uuid7()
    trigger_id = uuid7()
    action_id = uuid7()

    channels = LiveChannelRepository(db)
    await _expect_db_error(
        channels.find_by_external_id(LivePlatform.TIKTOK_LIVE, "channel-1")
    )
    await _expect_db_error(channels.find_by_id_for_user(channel_id, user_id))
    await _expect_db_error(channels.count_by_user(user_id))
    await _expect_db_error(channels.list_by_user(user_id))

    overlays = OverlayRepository(db)
    await _expect_db_error(overlays.find_by_token("token"))
    await _expect_db_error(overlays.find_by_ingest_token_hash("hash"))
    await _expect_db_error(overlays.find_by_id_for_user(overlay_id, user_id))
    await _expect_db_error(overlays.count_by_user(user_id))
    await _expect_db_error(overlays.list_by_user(user_id))

    triggers = LiveTriggerRepository(db)
    await _expect_db_error(
        triggers.find_all_matching(
            user_id,
            character_id,
            LivePlatform.TIKTOK_LIVE,
            LiveEventType.GIFT,
            "rose",
        )
    )
    await _expect_db_error(triggers.find_by_id_for_user(trigger_id, user_id))
    await _expect_db_error(triggers.list_by_character(character_id))
    await _expect_db_error(triggers.count_by_user(user_id))
    await _expect_db_error(triggers.list_by_user(user_id))

    events = LiveEventRepository(db)
    await _expect_db_error(events.find_by_external_event_id(overlay_id, "event-1"))
    await _expect_db_error(events.list_by_overlay(overlay_id))
    await _expect_db_error(events.list_by_user(user_id))
    await _expect_db_error(events.count_by_user(user_id))
    await _expect_db_error(events.find_by_id_for_user(event_id, user_id))
    await _expect_db_error(
        events.transition_status(
            event_id,
            allowed_from=(LiveEventStatus.RECEIVED,),
            to_status=LiveEventStatus.QUEUED,
        )
    )
    await _expect_db_error(events.delete_older_than(datetime.now(UTC)))

    actions = OverlayActionRepository(db)
    await _expect_db_error(actions.expire_overdue(datetime.now(UTC)))
    await _expect_db_error(actions.get_next_queued(overlay_id, datetime.now(UTC)))
    await _expect_db_error(
        actions.mark_played(action_id, overlay_id, datetime.now(UTC))
    )
    await _expect_db_error(actions.delete_terminal_before(datetime.now(UTC)))


async def test_payment_wallet_user_and_token_repository_errors() -> None:
    db = cast(DatabaseManager, BrokenDB())
    user_id = uuid7()
    payment_id = uuid7()
    wallet_id = uuid7()
    admin_id = uuid7()

    payments = PaymentRepository(db)
    await _expect_db_error(payments.find_by_payload("payload"))
    await _expect_db_error(payments.find_by_telegram_charge_id("charge"))
    await _expect_db_error(payments.find_pending_by_user(user_id))
    await _expect_db_error(payments.list_by_user(user_id))
    await _expect_db_error(
        payments.transition_status(
            payment_id,
            allowed_from=(PaymentStatus.PENDING,),
            to_status=PaymentStatus.COMPLETED,
        )
    )
    await _expect_db_error(
        payments.mark_completed(payment_id, telegram_payment_charge_id="charge")
    )
    await _expect_db_error(payments.cancel_pending(payment_id))

    transactions = TransactionRepository(db)
    await _expect_db_error(transactions.list_by_wallet(wallet_id))
    await _expect_db_error(transactions.list_by_user(user_id))
    await _expect_db_error(transactions.count_by_user(user_id))
    await _expect_db_error(transactions.list_by_payment(payment_id))

    users = UserRepository(db)
    await _expect_db_error(users.find_by_telegram_id(1001))
    await _expect_db_error(users.find_by_google_sub("sub"))
    await _expect_db_error(users.find_by_google_email("a@example.com"))
    await _expect_db_error(users.find_by_ids({user_id}))
    await _expect_db_error(users.update_last_active(user_id))
    await _expect_db_error(users.set_blocked(user_id, True))

    wallets = WalletRepository(db)
    await _expect_db_error(wallets.get_by_user_id(user_id))
    await _expect_db_error(wallets.get_by_user_id_for_update(user_id))
    await _expect_db_error(wallets.credit(user_id, 10))
    await _expect_db_error(wallets.debit(user_id, 10))
    with pytest.raises(SQLAlchemyError):
        await wallets._get_wallet_for_update(user_id)

    admins = AdminRepository(db)
    await _expect_db_error(admins.find_by_username("root"))

    admin_tokens = AdminRefreshTokenRepository(db)
    await _expect_db_error(admin_tokens.save(admin_id, "token", 7))
    await _expect_db_error(admin_tokens.find_by_token("token"))
    await _expect_db_error(admin_tokens.delete_by_token("token"))
    await _expect_db_error(admin_tokens.delete_by_admin_id(admin_id))
    await _expect_db_error(admin_tokens.delete_expired(datetime.now(UTC)))

    user_tokens = UserRefreshTokenRepository(db)
    await _expect_db_error(user_tokens.save(user_id, "token", 7))
    await _expect_db_error(user_tokens.find_by_token("token"))
    await _expect_db_error(user_tokens.delete_by_token("token"))
    await _expect_db_error(user_tokens.delete_by_user_id(user_id))
    await _expect_db_error(user_tokens.delete_expired(datetime.now(UTC)))
