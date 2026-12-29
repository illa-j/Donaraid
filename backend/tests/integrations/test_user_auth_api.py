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


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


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
) -> dict:
    response = await client.post(
        f"{API_PREFIX}/admins/login",
        json={"username": username, "password": password},
    )
    assert response.status_code == 200, response.text
    return response.json()


async def test_user_telegram_and_google_auth(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    telegram_payload = {
        "id": 1001,
        "first_name": "Alice",
        "username": "alice",
        "auth_date": 0,
        "hash": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
    }
    telegram_login = await client.post(
        f"{API_PREFIX}/users/auth/telegram", json=telegram_payload
    )
    assert telegram_login.status_code == 200, telegram_login.text
    tokens = telegram_login.json()
    access = tokens["access_token"]

    users = UserRepository(db_session)
    user = await users.find_by_telegram_id(1001)
    assert user is not None
    assert user.first_name == "Alice"
    wallet = await WalletRepository(db_session).get_by_user_id(user.id)
    assert wallet is not None
    assert wallet.balance == 0

    me = await client.get(f"{API_PREFIX}/users/me", headers=_auth(access))
    assert me.status_code == 200
    assert me.json()["id"] == str(user.id)
    assert me.json()["telegram_id"] == 1001

    anonymous_me = await client.get(f"{API_PREFIX}/users/me")
    assert anonymous_me.status_code == 401

    profile = await client.patch(
        f"{API_PREFIX}/users/me",
        headers=_auth(access),
        json={"username": "alice-new", "language_code": "uk"},
    )
    assert profile.status_code == 200
    assert profile.json()["username"] == "alice-new"
    assert profile.json()["language_code"] == "uk"

    forbidden_profile = await client.patch(
        f"{API_PREFIX}/users/me",
        headers=_auth(access),
        json={"is_blocked": True},
    )
    assert forbidden_profile.status_code == 422

    refreshed = await client.post(
        f"{API_PREFIX}/users/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refreshed.status_code == 200
    new_tokens = refreshed.json()
    reused = await client.post(
        f"{API_PREFIX}/users/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert reused.status_code == 401
    assert (
        await client.post(
            f"{API_PREFIX}/users/auth/refresh",
            json={"refresh_token": new_tokens["refresh_token"]},
        )
    ).status_code == 401

    google_login = await client.post(
        f"{API_PREFIX}/users/auth/google",
        json={"credential": "google-sub-1"},
    )
    assert google_login.status_code == 200
    google_access = google_login.json()["access_token"]
    google_me = await client.get(
        f"{API_PREFIX}/users/me", headers=_auth(google_access)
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
        f"{API_PREFIX}/users/auth/logout",
        json={"refresh_token": new_tokens["refresh_token"]},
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
            "hash": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        },
    )
    tokens = telegram_login.json()
    headers = _auth(tokens["access_token"])

    cannot_unlink = await client.delete(
        f"{API_PREFIX}/users/me/link/telegram", headers=headers
    )
    assert cannot_unlink.status_code == 422

    linked_google = await client.post(
        f"{API_PREFIX}/users/me/link/google",
        headers=headers,
        json={"credential": "google-2002"},
    )
    assert linked_google.status_code == 200
    assert linked_google.json()["google_sub"] == "google-2002"

    unlinked_telegram = await client.delete(
        f"{API_PREFIX}/users/me/link/telegram", headers=headers
    )
    assert unlinked_telegram.status_code == 200
    assert unlinked_telegram.json()["telegram_id"] is None

    cannot_unlink_google = await client.delete(
        f"{API_PREFIX}/users/me/link/google", headers=headers
    )
    assert cannot_unlink_google.status_code == 422

    other_login = await client.post(
        f"{API_PREFIX}/users/auth/telegram",
        json={
            "id": 3003,
            "first_name": "Cara",
            "auth_date": 0,
            "hash": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        },
    )
    other_headers = _auth(other_login.json()["access_token"])
    duplicate_link = await client.post(
        f"{API_PREFIX}/users/me/link/google",
        headers=other_headers,
        json={"credential": "google-2002"},
    )
    assert duplicate_link.status_code == 409


async def test_user_admin_management_and_blocking(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    await _create_admin(db_session)
    admin_tokens = await _login_admin(client)
    admin_headers = _auth(admin_tokens["access_token"])

    user_login = await client.post(
        f"{API_PREFIX}/users/auth/telegram",
        json={
            "id": 4004,
            "first_name": "Dana",
            "auth_date": 0,
            "hash": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        },
    )
    user_tokens = user_login.json()
    user_access = user_tokens["access_token"]

    users = UserRepository(db_session)
    user = await users.find_by_telegram_id(4004)
    assert user is not None

    anonymous_list = await client.get(f"{API_PREFIX}/users")
    assert anonymous_list.status_code == 401
    listing = await client.get(f"{API_PREFIX}/users", headers=admin_headers)
    assert listing.status_code == 200
    assert [item["id"] for item in listing.json()] == [str(user.id)]
    count = await client.get(
        f"{API_PREFIX}/users/count", headers=admin_headers
    )
    assert count.json() == 1
    fetched = await client.get(
        f"{API_PREFIX}/users/{user.id}", headers=admin_headers
    )
    assert fetched.status_code == 200

    patched = await client.post(
        f"{API_PREFIX}/users/{user.id}/block", headers=admin_headers
    )
    assert patched.status_code == 200
    assert patched.json()["is_blocked"] is True

    blocked_me = await client.get(
        f"{API_PREFIX}/users/me", headers=_auth(user_access)
    )
    assert blocked_me.status_code == 403
    blocked_refresh = await client.post(
        f"{API_PREFIX}/users/auth/refresh",
        json={"refresh_token": user_tokens["refresh_token"]},
    )
    assert blocked_refresh.status_code == 401

    unblocked = await client.post(
        f"{API_PREFIX}/users/{user.id}/unblock", headers=admin_headers
    )
    assert unblocked.status_code == 200
    assert unblocked.json()["is_blocked"] is False
    unblocked_me = await client.get(
        f"{API_PREFIX}/users/me", headers=_auth(user_access)
    )
    assert unblocked_me.status_code == 200

    created = await client.post(
        f"{API_PREFIX}/users",
        headers=admin_headers,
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
        f"{API_PREFIX}/users/{created_id}", headers=admin_headers
    )
    assert deleted.status_code == 204
    missing = await client.get(
        f"{API_PREFIX}/users/{created_id}", headers=admin_headers
    )
    assert missing.status_code == 404

