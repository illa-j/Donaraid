from datetime import UTC, datetime
from uuid import uuid7

import pytest
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.database.models import (
    AdminModel,
    AdminRefreshTokenModel,
    AnimationModel,
    Base,
    CharacterModel,
    CollectionModel,
    GenerationModel,
    PaymentModel,
    TransactionModel,
    UserModel,
    UserRefreshTokenModel,
    WalletModel,
)
from domain.entities import (
    Admin,
    AdminRefreshToken,
    Animation,
    Character,
    Collection,
    Generation,
    Payment,
    Transaction,
    User,
    UserRefreshToken,
    Wallet,
)
from domain.enums import (
    GenerationStatus,
    GenerationType,
    PaymentStatus,
    TransactionType,
)
from domain.security import TokenManager


def test_expected_tables_are_registered() -> None:
    assert {
        "admins",
        "admin_refresh_tokens",
        "users",
        "user_refresh_tokens",
        "wallets",
        "payments",
        "transactions",
        "characters",
        "animations",
        "collections",
        "collection_characters",
        "generations",
        "live_channels",
        "overlays",
        "live_triggers",
        "live_events",
        "overlay_actions",
    }.issubset(Base.metadata.tables)


async def test_related_models_round_trip_to_entities(
    db_session: AsyncSession,
) -> None:
    user = UserModel(
        id=uuid7(),
        first_name="Alice",
        username="alice",
        telegram_id=1001,
    )
    wallet = WalletModel(id=uuid7(), user=user, balance=100)
    payment = PaymentModel(
        id=uuid7(),
        user=user,
        credits=100,
        stars_amount=150,
        payload="invoice-payload",
        status=PaymentStatus.COMPLETED,
    )
    transaction = TransactionModel(
        id=uuid7(),
        wallet=wallet,
        payment=payment,
        type=TransactionType.TOP_UP,
        amount=100,
        balance_after=100,
        description="Wallet top-up",
    )
    character = CharacterModel(
        id=uuid7(),
        user=user,
        name="Bolt",
        model_url="https://cdn.example/bolt.glb",
        is_public=True,
    )
    animation = AnimationModel(
        id=uuid7(),
        character=character,
        name="Wave",
        file_url="https://cdn.example/wave.glb",
        duration_ms=1500,
    )
    collection = CollectionModel(
        id=uuid7(),
        user=user,
        name="Favorites",
        characters=[character],
    )
    character_generation = GenerationModel(
        id=uuid7(),
        user=user,
        type=GenerationType.CHARACTER,
        prompt="A friendly robot",
        input_image_url="https://cdn.example/input.jpg",
        character=character,
        credits_spent=50,
        idempotency_key="model-idem",
    )
    animation_generation = GenerationModel(
        id=uuid7(),
        user=user,
        type=GenerationType.ANIMATION,
        prompt="Wave hello",
        character=character,
        animation=animation,
        credits_spent=20,
    )
    db_session.add_all(
        [
            user,
            wallet,
            payment,
            transaction,
            character,
            animation,
            collection,
            character_generation,
            animation_generation,
        ]
    )
    await db_session.flush()

    assert isinstance(user.to_entity(), User)
    assert user.wallet is wallet
    assert wallet.user is user
    assert transaction.wallet is wallet
    assert transaction.payment is payment
    assert payment.transactions == [transaction]
    assert character.animations == [animation]
    assert character.collections == [collection]
    assert collection.characters == [character]

    wallet_entity = wallet.to_entity()
    assert isinstance(wallet_entity, Wallet)
    assert wallet_entity.balance == 100

    payment_entity = payment.to_entity()
    assert isinstance(payment_entity, Payment)
    assert payment_entity.status is PaymentStatus.COMPLETED
    assert payment_entity.stars_amount == 150
    assert payment_entity.credits == 100

    transaction_entity = transaction.to_entity()
    assert isinstance(transaction_entity, Transaction)
    assert transaction_entity.type is TransactionType.TOP_UP
    assert transaction_entity.amount == 100

    character_entity = character.to_entity()
    assert isinstance(character_entity, Character)
    assert character_entity.is_public is True

    animation_entity = animation.to_entity()
    assert isinstance(animation_entity, Animation)
    assert animation_entity.character_id == character.id

    collection_entity = collection.to_entity()
    assert isinstance(collection_entity, Collection)
    assert collection_entity.user_id == user.id

    generation_entity = character_generation.to_entity()
    assert isinstance(generation_entity, Generation)
    assert generation_entity.type is GenerationType.CHARACTER
    assert generation_entity.status is GenerationStatus.PENDING
    assert generation_entity.input_image_url == "https://cdn.example/input.jpg"
    assert generation_entity.idempotency_key == "model-idem"
    assert generation_entity.character_id == character.id
    assert animation_generation.type is GenerationType.ANIMATION
    assert animation_generation.animation_id == animation.id


async def test_model_defaults_and_admin(db_session: AsyncSession) -> None:
    user = UserModel(first_name="Bob", telegram_id=2002)
    wallet = WalletModel(user=user)
    character = CharacterModel(
        user=user,
        name="Private character",
        model_url="https://cdn.example/private.glb",
    )
    collection = CollectionModel(user=user, name="Private collection")
    admin = AdminModel(username="root", hashed_password="hashed")
    db_session.add_all([user, wallet, character, collection, admin])
    await db_session.flush()

    for model in (wallet, character, collection, admin):
        await db_session.refresh(model)

    assert wallet.balance == 0
    assert character.is_public is False
    assert collection.is_public is False
    assert admin.is_owner is False

    admin_entity = admin.to_entity()
    assert isinstance(admin_entity, Admin)
    assert admin_entity.username == "root"
    assert admin_entity.hashed_password == "hashed"


async def test_user_requires_identity(db_session: AsyncSession) -> None:
    db_session.add(UserModel(first_name="NoIdentity"))

    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


async def test_transaction_amount_must_match_type(db_session: AsyncSession) -> None:
    user = UserModel(first_name="Ledger", telegram_id=4004)
    wallet = WalletModel(user=user, balance=10)
    transaction = TransactionModel(
        wallet=wallet,
        type=TransactionType.TOP_UP,
        amount=-5,
        balance_after=5,
    )
    db_session.add_all([user, wallet, transaction])

    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


async def test_refresh_tokens_hash_and_verify(db_session: AsyncSession) -> None:
    user = UserModel(first_name="Token", telegram_id=5005)
    admin = AdminModel(username="token-admin", hashed_password="hashed")
    db_session.add_all([user, admin])
    await db_session.flush()

    raw_user_token = "user-refresh-token"
    raw_admin_token = "admin-refresh-token"
    user_token = UserRefreshTokenModel.create(
        user_id=user.id, days_valid=7, token=raw_user_token
    )
    admin_token = AdminRefreshTokenModel.create(
        admin_id=admin.id, days_valid=7, token=raw_admin_token
    )
    db_session.add_all([user_token, admin_token])
    await db_session.flush()

    assert user_token.hashed_token == TokenManager.hash_token(raw_user_token)
    assert len(user_token.hashed_token) == 64
    assert user_token.hashed_token != raw_user_token
    assert user_token.verify_token(raw_user_token) is True
    assert user_token.verify_token("wrong-token") is False
    assert admin_token.verify_token(raw_admin_token) is True

    with pytest.raises(AttributeError):
        _ = user_token.token

    assert isinstance(user_token.to_entity(), UserRefreshToken)
    assert isinstance(admin_token.to_entity(), AdminRefreshToken)
    await db_session.refresh(user, attribute_names=["refresh_tokens"])
    await db_session.refresh(admin, attribute_names=["refresh_tokens"])
    assert user.refresh_tokens == [user_token]
    assert admin.refresh_tokens == [admin_token]

    duplicate = UserRefreshTokenModel.create(
        user_id=user.id, days_valid=7, token=raw_user_token
    )
    db_session.add(duplicate)
    with pytest.raises(IntegrityError):
        await db_session.flush()
    await db_session.rollback()


def test_user_entity_provider_flags() -> None:
    assert User(id=uuid7(), first_name="Alice").has_telegram is False
    assert User(id=uuid7(), first_name="Alice").has_google is False
    assert User(id=uuid7(), first_name="Alice", telegram_id=1).has_telegram is True
    assert User(id=uuid7(), first_name="Alice", google_sub="sub").has_google is True


def test_admin_model_password_helpers_and_from_entity() -> None:
    admin = AdminModel.create("root", "StrongPass1")
    with pytest.raises(AttributeError, match="write-only"):
        _ = admin.password
    assert admin.needs_rehash() is False
    assert admin.verify_and_maybe_rehash("StrongPass1") is True
    assert admin.verify_and_maybe_rehash("WrongPass1") is False

    now = datetime.now(UTC)
    entity = Admin(
        id=uuid7(),
        username="root",
        hashed_password="hashed",
        created_at=now,
        updated_at=now,
    )
    model = AdminModel.from_entity(entity)
    assert model.id == entity.id
    assert model.hashed_password == "hashed"
    assert model.created_at == now
    assert model.updated_at == now
