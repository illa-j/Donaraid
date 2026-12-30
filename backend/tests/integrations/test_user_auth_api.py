from uuid import uuid7

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.api.main import API_PREFIX
from adapters.database.repositories import (
    AdminRepository,
    UserRepository,
    WalletRepository,
)
from domain.entities import Admin


async def _create_admin(
    db_session: AsyncSession,
    username: str = "root",
    password: str = "StrongPass1",
    is_owner: bool = True,
) -> Admin:
    return await AdminRepository(db_session).create(
        Admin(
            id=uuid7(),
            username=username,
            password=password,
            is_owner=is_owner,
        )
    )


async def _login_admin(
    client: httpx.AsyncClient,
    username: str = "root",
    password: str = "StrongPass1",
) -> dict[str, str]:
    response = await client.post(
        f"{API_PREFIX}/admins/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 204, response.text
    cookies = dict(response.cookies)
    client.cookies.clear()
    return cookies


async def test_user_telegram_and_google_auth(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    telegram_payload = {
        "id": 1001,
        "first_name": "Alice",
        "username": "alice",
        "auth_date": 0,
        "hash": "a" * 64,
    }
    telegram_login = await client.post(
        f"{API_PREFIX}/users/auth/telegram", json=telegram_payload
    )
    assert telegram_login.status_code == 204, telegram_login.text
    assert telegram_login.content == b""
    cookies = dict(telegram_login.cookies)
    client.cookies.clear()

    users = UserRepository(db_session)
    user = await users.find_by_telegram_id(1001)
    assert user is not None
    assert user.first_name == "Alice"
    wallet = await WalletRepository(db_session).get_by_user_id(user.id)
    assert wallet is not None
    assert wallet.balance == 0

    me = await client.get(f"{API_PREFIX}/users/me", cookies=cookies)
    assert me.status_code == 200
    assert me.json()["id"] == str(user.id)
    assert me.json()["telegram_id"] == 1001

    anonymous_me = await client.get(f"{API_PREFIX}/users/me")
    assert anonymous_me.status_code == 401

    profile = await client.patch(
        f"{API_PREFIX}/users/me",
        cookies=cookies,
        json={"username": "alice-new", "language_code": "uk"},
    )
    assert profile.status_code == 200
    assert profile.json()["username"] == "alice-new"
    assert profile.json()["language_code"] == "uk"

    forbidden_profile = await client.patch(
        f"{API_PREFIX}/users/me",
        cookies=cookies,
        json={"is_blocked": True},
    )
    assert forbidden_profile.status_code == 422

    refreshed = await client.post(
        f"{API_PREFIX}/users/auth/refresh", cookies=cookies
    )
    assert refreshed.status_code == 204
    new_cookies = dict(refreshed.cookies)
    client.cookies.clear()
    reused = await client.post(
        f"{API_PREFIX}/users/auth/refresh", cookies=cookies
    )
    assert reused.status_code == 401
    assert (
        await client.post(
            f"{API_PREFIX}/users/auth/refresh", cookies=new_cookies
        )
    ).status_code == 401

    google_login = await client.post(
        f"{API_PREFIX}/users/auth/google",
        json={"credential": "google-sub-1"},
    )
    assert google_login.status_code == 204
    google_cookies = dict(google_login.cookies)
    client.cookies.clear()
    google_me = await client.get(
        f"{API_PREFIX}/users/me", cookies=google_cookies
    )
    assert google_me.status_code == 200
    assert google_me.json()["google_sub"] == "google-sub-1"
    assert google_me.json()["google_email"] == "google-sub-1@example.com"

    bad_google = await client.post(
        f"{API_PREFIX}/users/auth/google",
        json={"credential": "invalid"},
    )
    assert bad_google.status_code == 401

    logout = await client.post(
        f"{API_PREFIX}/users/auth/logout", cookies=new_cookies
    )
    assert logout.status_code == 204


async def test_user_link_unlink_providers(
    client: httpx.AsyncClient,
) -> None:
    telegram_login = await client.post(
        f"{API_PREFIX}/users/auth/telegram",
        json={
            "id": 2002,
            "first_name": "Bob",
            "auth_date": 0,
            "hash": "a" * 64,
        },
    )
    assert telegram_login.status_code == 204
    cookies = dict(telegram_login.cookies)
    client.cookies.clear()

    cannot_unlink = await client.delete(
        f"{API_PREFIX}/users/me/link/telegram", cookies=cookies
    )
    assert cannot_unlink.status_code == 422

    linked_google = await client.post(
        f"{API_PREFIX}/users/me/link/google",
        cookies=cookies,
        json={"credential": "google-2002"},
    )
    assert linked_google.status_code == 200
    assert linked_google.json()["google_sub"] == "google-2002"

    unlinked_telegram = await client.delete(
        f"{API_PREFIX}/users/me/link/telegram", cookies=cookies
    )
    assert unlinked_telegram.status_code == 200
    assert unlinked_telegram.json()["telegram_id"] is None

    cannot_unlink_google = await client.delete(
        f"{API_PREFIX}/users/me/link/google", cookies=cookies
    )
    assert cannot_unlink_google.status_code == 422

    other_login = await client.post(
        f"{API_PREFIX}/users/auth/telegram",
        json={
            "id": 3003,
            "first_name": "Cara",
            "auth_date": 0,
            "hash": "a" * 64,
        },
    )
    assert other_login.status_code == 204
    other_cookies = dict(other_login.cookies)
    client.cookies.clear()
    duplicate_link = await client.post(
        f"{API_PREFIX}/users/me/link/google",
        cookies=other_cookies,
        json={"credential": "google-2002"},
    )
    assert duplicate_link.status_code == 409


async def test_user_admin_management_and_blocking(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    await _create_admin(db_session)
    admin_cookies = await _login_admin(client)

    user_login = await client.post(
        f"{API_PREFIX}/users/auth/telegram",
        json={
            "id": 4004,
            "first_name": "Dana",
            "auth_date": 0,
            "hash": "a" * 64,
        },
    )
    assert user_login.status_code == 204
    user_cookies = dict(user_login.cookies)
    client.cookies.clear()

    users = UserRepository(db_session)
    user = await users.find_by_telegram_id(4004)
    assert user is not None

    anonymous_list = await client.get(f"{API_PREFIX}/users")
    assert anonymous_list.status_code == 401
    listing = await client.get(
        f"{API_PREFIX}/users", cookies=admin_cookies
    )
    assert listing.status_code == 200
    assert [item["id"] for item in listing.json()] == [str(user.id)]
    count = await client.get(
        f"{API_PREFIX}/users/count", cookies=admin_cookies
    )
    assert count.json() == 1
    fetched = await client.get(
        f"{API_PREFIX}/users/{user.id}", cookies=admin_cookies
    )
    assert fetched.status_code == 200

    patched = await client.post(
        f"{API_PREFIX}/users/{user.id}/block", cookies=admin_cookies
    )
    assert patched.status_code == 200
    assert patched.json()["is_blocked"] is True

    blocked_me = await client.get(
        f"{API_PREFIX}/users/me", cookies=user_cookies
    )
    assert blocked_me.status_code == 403
    blocked_refresh = await client.post(
        f"{API_PREFIX}/users/auth/refresh", cookies=user_cookies
    )
    assert blocked_refresh.status_code == 401

    unblocked = await client.post(
        f"{API_PREFIX}/users/{user.id}/unblock", cookies=admin_cookies
    )
    assert unblocked.status_code == 200
    assert unblocked.json()["is_blocked"] is False
    unblocked_me = await client.get(
        f"{API_PREFIX}/users/me", cookies=user_cookies
    )
    assert unblocked_me.status_code == 200

    created = await client.post(
        f"{API_PREFIX}/users",
        cookies=admin_cookies,
        json={"first_name": "Eve", "telegram_id": 5005},
    )
    assert created.status_code == 201
    created_id = created.json()["id"]
    created_wallet = await WalletRepository(db_session).get_by_user_id(
        created_id
    )
    assert created_wallet is not None
    assert created_wallet.balance == 0

    deleted = await client.delete(
        f"{API_PREFIX}/users/{created_id}", cookies=admin_cookies
    )
    assert deleted.status_code == 204
    missing = await client.get(
        f"{API_PREFIX}/users/{created_id}", cookies=admin_cookies
    )
    assert missing.status_code == 404
