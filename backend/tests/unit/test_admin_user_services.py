from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid7

import pytest

from domain.entities import (
    Admin,
    AdminRefreshToken,
    GoogleAccountData,
    TelegramUserData,
    User,
    Wallet,
)
from domain.exceptions import (
    AccountBlockedError,
    ConflictError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    ValidationError,
)
from domain.security import TokenManager
from domain.services import AdminService, UserService


def _admin_service() -> tuple[
    AdminService,
    AsyncMock,
    AsyncMock,
    MagicMock,
    MagicMock,
    AsyncMock,
]:
    repository = AsyncMock()
    refresh_repository = AsyncMock()
    jwt_provider = MagicMock()
    password_hasher = MagicMock()
    uow = AsyncMock()
    service = AdminService(
        repository,
        refresh_repository,
        jwt_provider,
        password_hasher,
        uow,
        refresh_token_days=30,
        access_expires_in=3600,
        refresh_expires_in=604800,
    )
    return service, repository, refresh_repository, jwt_provider, password_hasher, uow


def _user_service() -> tuple[
    UserService,
    AsyncMock,
    AsyncMock,
    AsyncMock,
    MagicMock,
    AsyncMock,
    AsyncMock,
    AsyncMock,
]:
    repository = AsyncMock()
    wallet_repository = AsyncMock()
    refresh_repository = AsyncMock()
    jwt_provider = MagicMock()
    telegram_verifier = AsyncMock()
    google_verifier = AsyncMock()
    uow = AsyncMock()
    service = UserService(
        repository,
        wallet_repository,
        refresh_repository,
        jwt_provider,
        telegram_verifier,
        google_verifier,
        uow,
        refresh_token_days=30,
        access_expires_in=3600,
        refresh_expires_in=604800,
    )
    return (
        service,
        repository,
        wallet_repository,
        refresh_repository,
        jwt_provider,
        telegram_verifier,
        google_verifier,
        uow,
    )


async def test_admin_service_update_and_login_branches() -> None:
    (
        service,
        repository,
        refresh_repository,
        jwt_provider,
        hasher,
        uow,
    ) = _admin_service()
    admin_id = uuid7()
    admin = Admin(
        id=admin_id,
        username="root",
        hashed_password="old-hash",
        is_owner=False,
    )
    repository.get_by_id.return_value = admin
    repository.find_by_username.return_value = None

    unchanged = await service.update_admin(admin_id)
    assert unchanged is admin
    repository.update.assert_not_awaited()

    hasher.hash_password.return_value = "new-hash"
    updated_admin = Admin(
        id=admin_id,
        username="root",
        hashed_password="new-hash",
        is_owner=True,
    )
    repository.update.return_value = updated_admin
    result = await service.update_admin(
        admin_id, raw_password="StrongPass2", is_owner=True
    )
    assert result is updated_admin
    refresh_repository.delete_by_admin_id.assert_awaited_once_with(admin_id)
    uow.commit.assert_awaited()

    repository.update.side_effect = RuntimeError("db")
    with pytest.raises(RuntimeError):
        await service.update_admin(admin_id, is_owner=True)
    uow.rollback.assert_awaited()

    repository.update.side_effect = None
    repository.find_by_username.return_value = admin
    hasher.verify_password.return_value = True
    hasher.needs_rehash.return_value = True
    jwt_provider.create_refresh_token.return_value = "refresh"
    jwt_provider.create_access_token.return_value = "access"
    refresh_repository.save.return_value = None
    tokens = await service.login("root", "StrongPass1")
    assert tokens.access_token == "access"
    assert tokens.refresh_token == "refresh"
    assert tokens.access_expires_in == 3600
    assert tokens.refresh_expires_in == 604800
    repository.update.assert_awaited()
    uow.commit.assert_awaited()

    admin_without_id = Admin(username="root", hashed_password="old-hash")
    repository.find_by_username.return_value = admin_without_id
    hasher.needs_rehash.return_value = False
    with pytest.raises(InvalidCredentialsError):
        await service.login("root", "StrongPass1")

    repository.find_by_username.return_value = admin
    refresh_repository.save.side_effect = RuntimeError("save")
    with pytest.raises(RuntimeError):
        await service.login("root", "StrongPass1")
    uow.rollback.assert_awaited()


async def test_admin_service_refresh_logout_and_password_branches() -> None:
    (
        service,
        repository,
        refresh_repository,
        jwt_provider,
        hasher,
        uow,
    ) = _admin_service()
    admin_id = uuid7()
    admin = Admin(
        id=admin_id,
        username="root",
        hashed_password="old-hash",
    )
    repository.get_by_id.return_value = admin
    refresh_repository.delete_by_token.return_value = True

    jwt_provider.decode_refresh_token.return_value = {"admin_id": "bad"}
    with pytest.raises(InvalidRefreshTokenError):
        await service.refresh("refresh")

    jwt_provider.decode_refresh_token.return_value = {"admin_id": str(admin_id)}
    refresh_repository.find_by_token.return_value = None
    with pytest.raises(InvalidRefreshTokenError):
        await service.refresh("refresh")
    refresh_repository.delete_by_admin_id.assert_awaited_with(admin_id)

    expired = AdminRefreshToken(
        id=1,
        admin_id=admin_id,
        expires_at=datetime.now(UTC) - timedelta(days=1),
    )
    refresh_repository.find_by_token.return_value = expired
    with pytest.raises(InvalidRefreshTokenError):
        await service.refresh("refresh")
    refresh_repository.delete_by_token.assert_awaited_with("refresh")

    active = AdminRefreshToken(
        id=2,
        admin_id=admin_id,
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )
    refresh_repository.find_by_token.return_value = active
    repository.get_by_id.return_value = None
    with pytest.raises(InvalidRefreshTokenError):
        await service.refresh("refresh")

    repository.get_by_id.return_value = admin
    refresh_repository.delete_by_token.return_value = False
    with pytest.raises(InvalidRefreshTokenError):
        await service.refresh("refresh")
    refresh_repository.delete_by_admin_id.assert_awaited_with(admin_id)

    refresh_repository.delete_by_token.return_value = True
    refresh_repository.save.return_value = None
    jwt_provider.create_refresh_token.return_value = "new-refresh"
    jwt_provider.create_access_token.return_value = "new-access"
    tokens = await service.refresh("refresh")
    assert tokens.access_token == "new-access"

    refresh_repository.delete_by_token.return_value = True
    refresh_repository.save.side_effect = RuntimeError("save")
    with pytest.raises(RuntimeError):
        await service.refresh("refresh")
    uow.rollback.assert_awaited()

    refresh_repository.delete_by_token.side_effect = RuntimeError("delete")
    with pytest.raises(RuntimeError):
        await service.logout("refresh")
    uow.rollback.assert_awaited()

    refresh_repository.delete_by_token.side_effect = None
    assert await service.logout("refresh") is True

    admin_without_hash = Admin(id=admin_id, username="root", hashed_password=None)
    repository.get_by_id.return_value = admin_without_hash
    with pytest.raises(InvalidCredentialsError):
        await service.change_password(admin_id, "old", "NewStrongPass1")

    repository.get_by_id.return_value = admin
    hasher.verify_password.return_value = True
    hasher.hash_password.return_value = "new-hash"
    refresh_repository.delete_by_admin_id.return_value = True
    await service.change_password(admin_id, "old", "NewStrongPass1")
    refresh_repository.delete_by_admin_id.assert_awaited_with(admin_id)

    repository.update.side_effect = RuntimeError("update")
    with pytest.raises(RuntimeError):
        await service.change_password(admin_id, "old", "NewStrongPass1")
    uow.rollback.assert_awaited()


async def test_user_service_create_and_login_branches() -> None:
    (
        service,
        repository,
        wallet_repository,
        refresh_repository,
        jwt_provider,
        telegram_verifier,
        google_verifier,
        uow,
    ) = _user_service()
    user = User(id=uuid7(), first_name="Alice", telegram_id=1001)
    other = User(id=uuid7(), first_name="Bob", telegram_id=2002)

    with pytest.raises(ValidationError):
        await service.create(User(id=uuid7(), first_name="No identity"))

    repository.find_by_telegram_id.return_value = other
    with pytest.raises(ConflictError):
        await service.create(user)

    repository.find_by_telegram_id.return_value = None
    repository.find_by_google_sub.return_value = other
    with pytest.raises(ConflictError):
        await service.create(User(id=uuid7(), first_name="G", google_sub="sub-1"))

    repository.find_by_google_sub.return_value = None
    repository.create.return_value = user
    created = await service.create(user)
    assert created is user
    wallet_repository.create.assert_awaited_once()
    assert isinstance(wallet_repository.create.await_args.args[0], Wallet)
    uow.commit.assert_awaited()

    repository.create.side_effect = RuntimeError("create")
    with pytest.raises(RuntimeError):
        await service.create(user)
    uow.rollback.assert_awaited()

    repository.create.side_effect = None
    telegram_verifier.verify.return_value = TelegramUserData(
        telegram_id=3003, first_name="Alice"
    )
    repository.find_by_telegram_id.return_value = None
    repository.update_last_active.side_effect = RuntimeError("update")
    with pytest.raises(RuntimeError):
        await service.login_telegram({"id": 3003})
    uow.rollback.assert_awaited()

    existing = User(id=uuid7(), first_name="G", google_sub="google-sub")
    google_verifier.verify.return_value = GoogleAccountData(
        sub="google-sub", email="g@example.com"
    )
    repository.find_by_google_sub.return_value = existing
    repository.update_last_active.side_effect = None
    refresh_repository.save.return_value = None
    jwt_provider.create_refresh_token.return_value = "refresh"
    jwt_provider.create_access_token.return_value = "access"
    tokens = await service.login_google("credential")
    assert tokens.access_token == "access"
    assert tokens.refresh_token == "refresh"


async def test_user_service_refresh_and_logout_branches() -> None:
    (
        service,
        repository,
        _wallet_repository,
        refresh_repository,
        jwt_provider,
        _telegram_verifier,
        _google_verifier,
        uow,
    ) = _user_service()
    user_id = uuid7()
    user = User(id=user_id, first_name="Alice", telegram_id=1001)
    refresh_repository.delete_by_token.return_value = True
    refresh_repository.save.return_value = None
    jwt_provider.create_refresh_token.return_value = "refresh-new"
    jwt_provider.create_access_token.return_value = "access-new"

    jwt_provider.decode_refresh_token.return_value = {"user_id": "bad"}
    with pytest.raises(InvalidRefreshTokenError):
        await service.refresh("refresh")

    jwt_provider.decode_refresh_token.return_value = {"user_id": str(user_id)}
    refresh_repository.find_by_token.return_value = None
    with pytest.raises(InvalidRefreshTokenError):
        await service.refresh("refresh")
    refresh_repository.delete_by_user_id.assert_awaited_with(user_id)

    expired = AdminRefreshToken(
        id=1,
        admin_id=user_id,
        expires_at=datetime.now(UTC) - timedelta(days=1),
    )
    refresh_repository.find_by_token.return_value = expired
    with pytest.raises(InvalidRefreshTokenError):
        await service.refresh("refresh")
    refresh_repository.delete_by_token.assert_awaited_with("refresh")

    active = AdminRefreshToken(
        id=2,
        admin_id=user_id,
        expires_at=datetime.now(UTC) + timedelta(days=1),
    )
    refresh_repository.find_by_token.return_value = active
    repository.get_by_id.return_value = None
    with pytest.raises(InvalidRefreshTokenError):
        await service.refresh("refresh")

    blocked = User(id=user_id, first_name="Alice", telegram_id=1001, is_blocked=True)
    repository.get_by_id.return_value = blocked
    with pytest.raises(AccountBlockedError):
        await service.refresh("refresh")

    repository.get_by_id.return_value = user
    refresh_repository.delete_by_token.return_value = False
    with pytest.raises(InvalidRefreshTokenError):
        await service.refresh("refresh")

    refresh_repository.delete_by_token.return_value = True
    tokens = await service.refresh("refresh")
    assert tokens.access_token == "access-new"

    refresh_repository.save.side_effect = RuntimeError("save")
    with pytest.raises(RuntimeError):
        await service.refresh("refresh")
    uow.rollback.assert_awaited()

    refresh_repository.delete_by_token.side_effect = RuntimeError("delete")
    with pytest.raises(RuntimeError):
        await service.logout("refresh")
    uow.rollback.assert_awaited()


async def test_user_service_profile_and_links_branches() -> None:
    (
        service,
        repository,
        _wallet_repository,
        refresh_repository,
        _jwt_provider,
        telegram_verifier,
        google_verifier,
        uow,
    ) = _user_service()
    user_id = uuid7()
    user = User(
        id=user_id,
        first_name="Alice",
        telegram_id=1001,
        google_sub="google-sub",
        google_email="alice@example.com",
    )
    repository.get_by_id.return_value = user

    with pytest.raises(ValidationError):
        await service.update_profile(user_id, is_blocked=True)
    assert await service.update_profile(user_id) is user
    repository.update.return_value = user
    updated = await service.update_profile(user_id, first_name="New")
    assert updated is user
    assert repository.update.await_args.kwargs == {"first_name": "New"}
    repository.update.side_effect = RuntimeError("update")
    with pytest.raises(RuntimeError):
        await service.update_profile(user_id, first_name="New")
    uow.rollback.assert_awaited()

    repository.update.side_effect = None
    telegram_verifier.verify.return_value = TelegramUserData(
        telegram_id=4004,
        first_name="Alice",
        username="alice",
        photo_url="https://cdn.example/a.jpg",
    )
    repository.find_by_telegram_id.return_value = None
    await service.link_telegram(user_id, {})
    update_kwargs = repository.update.await_args.kwargs
    assert update_kwargs["telegram_id"] == 4004
    assert update_kwargs["username"] == "alice"
    assert update_kwargs["photo_url"] == "https://cdn.example/a.jpg"

    google_verifier.verify.return_value = GoogleAccountData(
        sub="google-new",
        email="new@example.com",
        picture="https://cdn.example/pic.jpg",
    )
    repository.find_by_google_sub.return_value = None
    repository.update.side_effect = RuntimeError("update")
    with pytest.raises(RuntimeError):
        await service.link_telegram(user_id, {})
    with pytest.raises(RuntimeError):
        await service.unlink_telegram(user_id)
    with pytest.raises(RuntimeError):
        await service.link_google(user_id, "credential")
    with pytest.raises(RuntimeError):
        await service.unlink_google(user_id)

    repository.update.side_effect = None
    await service.link_google(user_id, "credential")
    google_fields = repository.update.await_args.kwargs
    assert google_fields["google_sub"] == "google-new"
    assert google_fields["photo_url"] == "https://cdn.example/pic.jpg"

    await service.unlink_google(user_id)
    assert repository.update.await_args.kwargs == {
        "google_sub": None,
        "google_email": None,
    }

    repository.set_blocked.return_value = None
    with pytest.raises(InvalidRefreshTokenError):
        await service.set_blocked(user_id, True)
    repository.set_blocked.return_value = user
    refresh_repository.delete_by_user_id.side_effect = RuntimeError("delete")
    with pytest.raises(RuntimeError):
        await service.set_blocked(user_id, True)
    uow.rollback.assert_awaited()


async def test_user_service_login_edge_branches() -> None:
    (
        service,
        repository,
        _wallet_repository,
        _refresh_repository,
        _jwt_provider,
        telegram_verifier,
        google_verifier,
        uow,
    ) = _user_service()
    blocked = User(id=uuid7(), first_name="Alice", telegram_id=1001, is_blocked=True)
    telegram_verifier.verify.return_value = TelegramUserData(
        telegram_id=1001, first_name="Alice"
    )
    repository.find_by_telegram_id.return_value = blocked
    with pytest.raises(AccountBlockedError):
        await service.login_telegram({"id": 1001})
    uow.rollback.assert_awaited()

    existing = User(id=uuid7(), first_name="G", google_sub="google-sub")
    google_verifier.verify.return_value = GoogleAccountData(
        sub="google-sub", email="g@example.com"
    )
    repository.find_by_google_sub.return_value = existing
    repository.update_last_active.side_effect = RuntimeError("update")
    with pytest.raises(RuntimeError, match="update"):
        await service.login_google("credential")
    uow.rollback.assert_awaited()

    user = User(id=uuid7(), first_name="Alice", telegram_id=2002)
    repository.get_by_id.return_value = user
    repository.find_by_google_sub.return_value = None
    repository.update.return_value = user
    google_verifier.verify.return_value = GoogleAccountData(
        sub="google-new", email="new@example.com", picture=None
    )
    await service.link_google(user.id, "credential")
    assert "photo_url" not in repository.update.await_args.kwargs


async def test_user_service_refresh_accepts_naive_expiry() -> None:
    (
        service,
        repository,
        _wallet_repository,
        refresh_repository,
        jwt_provider,
        _telegram_verifier,
        _google_verifier,
        _uow,
    ) = _user_service()
    user_id = uuid7()
    user = User(id=user_id, first_name="Alice", telegram_id=1001)
    repository.get_by_id.return_value = user
    naive_future = (datetime.now(UTC) + timedelta(days=1)).replace(tzinfo=None)
    refresh_repository.find_by_token.return_value = AdminRefreshToken(
        id=3, admin_id=user_id, expires_at=naive_future
    )
    jwt_provider.decode_refresh_token.return_value = {"user_id": str(user_id)}
    refresh_repository.delete_by_token.return_value = True
    refresh_repository.save.return_value = None
    jwt_provider.create_refresh_token.return_value = "refresh-new"
    jwt_provider.create_access_token.return_value = "access-new"

    tokens = await service.refresh("refresh")
    assert tokens.access_token == "access-new"


async def test_user_service_telegram_registration_and_token_issuance() -> None:
    (
        service,
        repository,
        wallet_repository,
        refresh_repository,
        jwt_provider,
        telegram_verifier,
        _google_verifier,
        uow,
    ) = _user_service()
    telegram_verifier.verify.return_value = TelegramUserData(
        telegram_id=9009,
        first_name="Alice",
        username="alice",
        last_name="Smith",
        language_code="uk",
        photo_url="https://cdn.example/a.jpg",
    )
    repository.find_by_telegram_id.return_value = None
    created_users: list[User] = []

    async def create_user(user: User) -> User:
        created_users.append(user)
        return user

    repository.create.side_effect = create_user
    wallet_repository.create.return_value = None
    jwt_provider.create_refresh_token.return_value = "refresh-token"
    jwt_provider.create_access_token.return_value = "access-token"
    refresh_repository.save.return_value = None

    tokens = await service.login_telegram({"id": 9009})
    assert tokens.access_token == "access-token"
    assert tokens.refresh_token == "refresh-token"
    assert tokens.access_expires_in == 3600
    assert tokens.refresh_expires_in == 604800

    assert len(created_users) == 1
    user = created_users[0]
    assert isinstance(user.id, UUID)
    assert user.first_name == "Alice"
    assert user.telegram_id == 9009
    assert user.username == "alice"
    assert user.last_name == "Smith"
    assert user.language_code == "uk"
    assert user.photo_url == "https://cdn.example/a.jpg"

    wallet = wallet_repository.create.await_args.args[0]
    assert isinstance(wallet, Wallet)
    assert isinstance(wallet.id, UUID)
    assert wallet.user_id == user.id
    assert wallet.balance == 0

    token_data = {"sub": str(user.id), "user_id": str(user.id)}
    jwt_provider.create_refresh_token.assert_called_once_with(token_data)
    jwt_provider.create_access_token.assert_called_once_with(
        {**token_data, "session": TokenManager.hash_token("refresh-token")}
    )
    refresh_repository.save.assert_awaited_once_with(user.id, "refresh-token", 30)
    repository.update_last_active.assert_awaited_once_with(user.id)
    uow.commit.assert_awaited()


async def test_user_service_ensure_bot_user_branches() -> None:
    (
        service,
        repository,
        wallet_repository,
        _refresh_repository,
        _jwt_provider,
        _telegram_verifier,
        _google_verifier,
        uow,
    ) = _user_service()
    data = TelegramUserData(
        telegram_id=9101,
        first_name="Bot Alice",
        username="bot_alice",
        last_name="Smith",
        language_code="uk",
    )

    blocked = User(
        id=uuid7(),
        first_name="Blocked",
        telegram_id=9101,
        is_blocked=True,
    )
    repository.find_by_telegram_id.return_value = blocked
    with pytest.raises(AccountBlockedError):
        await service.ensure_bot_user(data)

    existing = User(
        id=uuid7(),
        first_name="Old",
        telegram_id=9101,
        username="old",
    )
    updated = User(
        id=existing.id,
        first_name="Bot Alice",
        telegram_id=9101,
        username="bot_alice",
        last_name="Smith",
        language_code="uk",
    )
    repository.find_by_telegram_id.return_value = existing
    repository.update.return_value = updated
    result = await service.ensure_bot_user(data)
    assert result is updated
    assert repository.update.await_args.kwargs == {
        "first_name": "Bot Alice",
        "username": "bot_alice",
        "last_name": "Smith",
        "language_code": "uk",
    }
    uow.commit.assert_awaited()

    repository.update.side_effect = RuntimeError("update")
    with pytest.raises(RuntimeError, match="update"):
        await service.ensure_bot_user(data)
    uow.rollback.assert_awaited()
    repository.update.side_effect = None

    repository.find_by_telegram_id.return_value = existing
    unchanged_data = TelegramUserData(
        telegram_id=9101,
        first_name="Old",
        username="old",
    )
    assert await service.ensure_bot_user(unchanged_data) is existing

    other = User(id=uuid7(), first_name="Other", telegram_id=9202)
    concurrent = User(id=uuid7(), first_name="Concurrent", telegram_id=9101)
    repository.find_by_telegram_id.side_effect = [None, other, concurrent]
    assert await service.ensure_bot_user(data) is concurrent
    uow.rollback.assert_awaited()

    repository.find_by_telegram_id.side_effect = [None, other, None]
    with pytest.raises(ConflictError):
        await service.ensure_bot_user(data)

    concurrent_blocked = User(
        id=uuid7(),
        first_name="Concurrent",
        telegram_id=9101,
        is_blocked=True,
    )
    repository.find_by_telegram_id.side_effect = [None, other, concurrent_blocked]
    with pytest.raises(AccountBlockedError):
        await service.ensure_bot_user(data)

    repository.find_by_telegram_id.side_effect = None
    repository.find_by_telegram_id.return_value = None
    repository.create.side_effect = RuntimeError("create")
    with pytest.raises(RuntimeError, match="create"):
        await service.ensure_bot_user(data)
    uow.rollback.assert_awaited()

    created = User(
        id=uuid7(),
        first_name="Bot Alice",
        telegram_id=9101,
        username="bot_alice",
        last_name="Smith",
        language_code="uk",
    )
    repository.create.side_effect = None
    repository.create.return_value = created
    wallet_repository.create.return_value = None
    assert await service.ensure_bot_user(data) is created
    wallet = wallet_repository.create.await_args.args[0]
    assert isinstance(wallet, Wallet)
    assert wallet.user_id == created.id
    assert wallet.balance == 0
    uow.commit.assert_awaited()
