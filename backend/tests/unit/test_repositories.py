from uuid import UUID, uuid7

import pytest

from adapters.database import DatabaseManager
from adapters.database.repositories import (
    AdminRefreshTokenRepository,
    AdminRepository,
    AnimationRepository,
    CharacterRepository,
    CollectionRepository,
    GenerationRepository,
    PaymentRepository,
    TransactionRepository,
    UserRefreshTokenRepository,
    UserRepository,
    WalletRepository,
)
from domain.entities import (
    Admin,
    Animation,
    Character,
    Collection,
    Generation,
    Payment,
    User,
    Wallet,
)
from domain.enums import (
    GenerationStatus,
    GenerationType,
    PaymentStatus,
    TransactionType,
)
from domain.exceptions import (
    InsufficientBalanceError,
    NotFoundError,
    NumberValidationError,
)


async def _create_user(
    db: DatabaseManager,
    *,
    telegram_id: int | None = 1001,
    google_sub: str | None = None,
    google_email: str | None = None,
    first_name: str = "Alice",
) -> User:
    return await UserRepository(db).create(
        User(
            id=uuid7(),
            first_name=first_name,
            telegram_id=telegram_id,
            google_sub=google_sub,
            google_email=google_email,
        )
    )


async def _create_character(
    db: DatabaseManager,
    user_id: UUID,
    *,
    name: str = "Hero",
    is_public: bool = False,
) -> Character:
    return await CharacterRepository(db).create(
        Character(
            id=uuid7(),
            user_id=user_id,
            name=name,
            model_url="https://cdn.example/model.glb",
            is_public=is_public,
        )
    )


async def test_admin_and_user_repositories(db: DatabaseManager) -> None:
    admins = AdminRepository(db)
    admin = await admins.create(
        Admin(id=uuid7(), username="root", password="StrongPass1")
    )
    assert admin.hashed_password != "StrongPass1"
    assert await admins.find_by_username("root") == admin
    assert await admins.find_by_username("missing") is None

    users = UserRepository(db)
    alice = await _create_user(db, telegram_id=1001)
    bob = await _create_user(
        db,
        telegram_id=None,
        google_sub="google-123",
        google_email="bob@example.com",
        first_name="Bob",
    )

    assert await users.find_by_telegram_id(1001) == alice
    assert await users.find_by_google_sub("google-123") == bob
    assert await users.find_by_google_email("bob@example.com") == bob
    assert {user.id for user in await users.find_by_ids({alice.id, bob.id})} == {
        alice.id,
        bob.id,
    }
    assert await users.find_by_ids(set()) == []

    assert await users.update_last_active(alice.id) is True
    updated = await users.get_by_id(alice.id)
    assert updated is not None
    assert updated.last_active_at is not None

    blocked = await users.set_blocked(alice.id, True)
    assert blocked is not None
    assert blocked.is_blocked is True
    assert await users.set_blocked(uuid7(), True) is None


async def test_refresh_token_repositories(db: DatabaseManager) -> None:
    user = await _create_user(db)
    admin = await AdminRepository(db).create(
        Admin(id=uuid7(), username="root", password="StrongPass1")
    )
    assert admin.id is not None

    user_tokens = UserRefreshTokenRepository(db)
    saved = await user_tokens.save(user.id, "user-token-1", 7)
    assert saved.user_id == user.id
    assert await user_tokens.find_by_token("user-token-1") == saved
    assert await user_tokens.find_by_token("missing") is None

    await user_tokens.save(user.id, "user-token-2", 7)
    assert await user_tokens.delete_by_token("user-token-1") is True
    assert await user_tokens.delete_by_token("user-token-1") is False
    assert await user_tokens.delete_by_user_id(user.id) is True
    assert await user_tokens.delete_by_user_id(user.id) is False

    admin_tokens = AdminRefreshTokenRepository(db)
    saved_admin = await admin_tokens.save(admin.id, "admin-token-1", 7)
    assert saved_admin.admin_id == admin.id
    assert await admin_tokens.find_by_token("admin-token-1") == saved_admin
    assert await admin_tokens.delete_by_token("admin-token-1") is True
    await admin_tokens.save(admin.id, "admin-token-2", 7)
    assert await admin_tokens.delete_by_admin_id(admin.id) is True
    assert await admin_tokens.delete_by_admin_id(admin.id) is False


async def test_wallet_repository_credit_and_debit(db: DatabaseManager) -> None:
    user = await _create_user(db)
    wallets = WalletRepository(db)
    wallet = await wallets.create(Wallet(id=uuid7(), user_id=user.id))
    assert await wallets.get_by_user_id(user.id) == wallet
    assert await wallets.get_by_user_id_for_update(user.id) == wallet

    top_up = await wallets.credit(user.id, 100, description="Top-up")
    assert top_up.type is TransactionType.TOP_UP
    assert top_up.amount == 100
    assert top_up.balance_after == 100
    wallet_after_top_up = await wallets.get_by_id(wallet.id)
    assert wallet_after_top_up is not None
    assert wallet_after_top_up.balance == 100

    spend = await wallets.debit(user.id, 30, description="Spend")
    assert spend.type is TransactionType.SPEND
    assert spend.amount == -30
    assert spend.balance_after == 70
    wallet_after_spend = await wallets.get_by_id(wallet.id)
    assert wallet_after_spend is not None
    assert wallet_after_spend.balance == 70

    with pytest.raises(InsufficientBalanceError):
        await wallets.debit(user.id, 100)
    wallet_after_failed_spend = await wallets.get_by_id(wallet.id)
    assert wallet_after_failed_spend is not None
    assert wallet_after_failed_spend.balance == 70

    with pytest.raises(NumberValidationError):
        await wallets.credit(user.id, 0)

    with pytest.raises(NotFoundError):
        await wallets.credit(uuid7(), 10)


async def test_payment_repository_lifecycle(db: DatabaseManager) -> None:
    user = await _create_user(db)
    payments = PaymentRepository(db)
    payment = await payments.create(
        Payment(
            id=uuid7(),
            user_id=user.id,
            credits=100,
            stars_amount=150,
            payload="payload-1",
        )
    )

    assert await payments.find_by_payload("payload-1") == payment
    assert await payments.find_pending_by_user(user.id) == payment
    assert [item.id for item in await payments.list_by_user(user.id)] == [payment.id]
    assert await payments.list_by_user(user.id, status=PaymentStatus.COMPLETED) == []

    assert (
        await payments.mark_completed(
            payment.id,
            telegram_payment_charge_id="charge-1",
            provider_payment_charge_id="provider-1",
        )
        is True
    )
    completed = await payments.get_by_id(payment.id)
    assert completed is not None
    assert completed.status is PaymentStatus.COMPLETED
    assert completed.completed_at is not None
    assert await payments.find_by_telegram_charge_id("charge-1") == completed

    assert (
        await payments.mark_completed(payment.id, telegram_payment_charge_id="charge-2")
        is False
    )
    assert await payments.cancel_pending(payment.id) is False

    second = await payments.create(
        Payment(
            id=uuid7(),
            user_id=user.id,
            credits=50,
            stars_amount=75,
            payload="payload-2",
        )
    )
    assert await payments.cancel_pending(second.id) is True
    second_after_cancel = await payments.get_by_id(second.id)
    assert second_after_cancel is not None
    assert second_after_cancel.status is PaymentStatus.CANCELLED


async def test_transaction_repository(db: DatabaseManager) -> None:
    user = await _create_user(db)
    wallets = WalletRepository(db)
    wallet = await wallets.create(Wallet(id=uuid7(), user_id=user.id))
    payment = await PaymentRepository(db).create(
        Payment(
            id=uuid7(),
            user_id=user.id,
            credits=100,
            stars_amount=150,
            payload="payload-1",
        )
    )

    await wallets.credit(user.id, 100, payment_id=payment.id, description="Top-up")
    await wallets.debit(user.id, 20, description="Spend")

    transactions = TransactionRepository(db)
    by_wallet = await transactions.list_by_wallet(wallet.id)
    assert {item.type for item in by_wallet} == {
        TransactionType.TOP_UP,
        TransactionType.SPEND,
    }
    assert len(by_wallet) == 2

    only_spend = await transactions.list_by_wallet(
        wallet.id, type=TransactionType.SPEND
    )
    assert [item.type for item in only_spend] == [TransactionType.SPEND]

    by_user = await transactions.list_by_user(user.id)
    assert len(by_user) == 2
    by_payment = await transactions.list_by_payment(payment.id)
    assert len(by_payment) == 1
    assert by_payment[0].payment_id == payment.id


async def test_character_and_animation_repositories(db: DatabaseManager) -> None:
    user = await _create_user(db)
    other = await _create_user(db, telegram_id=2002, first_name="Bob")
    public_character = await _create_character(
        db, user.id, name="Public", is_public=True
    )
    private_character = await _create_character(
        db, user.id, name="Private", is_public=False
    )
    other_public = await _create_character(
        db, other.id, name="Other public", is_public=True
    )

    characters = CharacterRepository(db)
    user_characters = await characters.list_by_user(user.id)
    assert {item.id for item in user_characters} == {
        public_character.id,
        private_character.id,
    }
    public_list = await characters.list_public()
    assert {item.id for item in public_list} == {
        public_character.id,
        other_public.id,
    }
    assert (
        await characters.find_by_id_for_user(public_character.id, user.id)
        == public_character
    )
    assert await characters.find_by_id_for_user(public_character.id, other.id) is None

    animations = AnimationRepository(db)
    wave = await animations.create(
        Animation(
            id=uuid7(),
            character_id=public_character.id,
            name="Wave",
            file_url="https://cdn.example/wave.glb",
        )
    )
    bow = await animations.create(
        Animation(
            id=uuid7(),
            character_id=public_character.id,
            name="Bow",
            file_url="https://cdn.example/bow.glb",
        )
    )
    other_animation = await animations.create(
        Animation(
            id=uuid7(),
            character_id=other_public.id,
            name="Dance",
            file_url="https://cdn.example/dance.glb",
        )
    )

    character_animations = await animations.list_by_character(public_character.id)
    assert {item.id for item in character_animations} == {wave.id, bow.id}
    assert await animations.find_by_id_for_user(wave.id, user.id) == wave
    assert await animations.find_by_id_for_user(wave.id, other.id) is None
    assert other_animation.character_id == other_public.id


async def test_collection_repository(db: DatabaseManager) -> None:
    user = await _create_user(db)
    other = await _create_user(db, telegram_id=2002, first_name="Bob")
    character_one = await _create_character(db, user.id, name="One")
    character_two = await _create_character(db, user.id, name="Two")

    collections = CollectionRepository(db)
    public_collection = await collections.create(
        Collection(id=uuid7(), user_id=user.id, name="Public", is_public=True)
    )
    private_collection = await collections.create(
        Collection(id=uuid7(), user_id=user.id, name="Private", is_public=False)
    )

    assert {item.id for item in await collections.list_by_user(user.id)} == {
        public_collection.id,
        private_collection.id,
    }
    assert [item.id for item in await collections.list_public()] == [
        public_collection.id
    ]
    assert (
        await collections.find_by_id_for_user(public_collection.id, user.id)
        == public_collection
    )
    assert await collections.find_by_id_for_user(public_collection.id, other.id) is None

    assert (
        await collections.add_character(public_collection.id, character_one.id) is True
    )
    assert (
        await collections.add_character(public_collection.id, character_one.id) is False
    )
    assert (
        await collections.add_character(public_collection.id, character_two.id) is True
    )
    assert {
        item.id for item in await collections.list_characters(public_collection.id)
    } == {
        character_one.id,
        character_two.id,
    }
    assert (
        await collections.remove_character(public_collection.id, character_one.id)
        is True
    )
    assert (
        await collections.remove_character(public_collection.id, character_one.id)
        is False
    )
    assert [
        item.id for item in await collections.list_characters(public_collection.id)
    ] == [character_two.id]


async def test_generation_repository_lifecycle(db: DatabaseManager) -> None:
    user = await _create_user(db)
    character = await _create_character(db, user.id, name="Generated")

    generations = GenerationRepository(db)
    character_generation = await generations.create(
        Generation(
            id=uuid7(),
            user_id=user.id,
            type=GenerationType.CHARACTER,
            prompt="A friendly robot",
            input_image_url="https://cdn.example/input.jpg",
            credits_spent=50,
        )
    )
    animation_generation = await generations.create(
        Generation(
            id=uuid7(),
            user_id=user.id,
            type=GenerationType.ANIMATION,
            prompt="Wave hello",
            credits_spent=20,
        )
    )

    assert await generations.find_by_id(character_generation.id) == character_generation
    assert (
        await generations.find_by_id(character_generation.id, for_update=True)
        == character_generation
    )
    assert {item.id for item in await generations.list_by_user(user.id)} == {
        character_generation.id,
        animation_generation.id,
    }
    assert [
        item.id
        for item in await generations.list_by_user(
            user.id, type=GenerationType.CHARACTER
        )
    ] == [character_generation.id]
    assert {item.id for item in await generations.list_active()} >= {
        character_generation.id,
        animation_generation.id,
    }

    assert await generations.claim_for_submit(character_generation.id) is True
    assert await generations.claim_for_submit(character_generation.id) is False
    assert (
        await generations.set_submitted(
            character_generation.id,
            "runpod-job-1",
            "endpoint-1",
        )
        is True
    )
    assert (
        await generations.set_submitted(character_generation.id, "runpod-job-2")
        is False
    )
    submitted = await generations.find_by_runpod_job_id("runpod-job-1")
    assert submitted is not None
    assert submitted.runpod_endpoint_id == "endpoint-1"

    assert (
        await generations.finish(
            character_generation.id,
            GenerationStatus.COMPLETED,
            character_id=character.id,
        )
        is True
    )
    finished = await generations.find_by_id(character_generation.id)
    assert finished is not None
    assert finished.status is GenerationStatus.COMPLETED
    assert finished.character_id == character.id
    assert finished.completed_at is not None
    assert (
        await generations.finish(character_generation.id, GenerationStatus.COMPLETED)
        is False
    )

    assert await generations.cancel_active_for_user(user.id) == 1
    cancelled = await generations.find_by_id(animation_generation.id)
    assert cancelled is not None
    assert cancelled.status is GenerationStatus.CANCELLED
    assert await generations.cancel_active_for_user(user.id) == 0
