from datetime import timedelta
from uuid import uuid7

import httpx

from adapters.api.main import API_PREFIX
from adapters.tokens import JwtProvider


def _auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


async def test_user_access_token_invalid_expired_and_deleted(
    client: httpx.AsyncClient,
    admin_headers: dict[str, str],
    login_user,
) -> None:
    assert (
        await client.get(
            f"{API_PREFIX}/users/me", headers=_auth("not-a-token")
        )
    ).status_code == 401

    user_headers, user_id = await login_user(3101, "Alice")
    provider = JwtProvider()
    expired = provider.create_access_token(
        {"sub": user_id, "user_id": user_id},
        expires_delta=timedelta(seconds=-1),
    )
    expired_response = await client.get(
        f"{API_PREFIX}/users/me", headers=_auth(expired)
    )
    assert expired_response.status_code == 401

    expired_refresh = provider.create_refresh_token(
        {"sub": user_id, "user_id": user_id},
        expires_delta=timedelta(seconds=-1),
    )
    expired_refresh_response = await client.post(
        f"{API_PREFIX}/users/auth/refresh",
        json={"refresh_token": expired_refresh},
    )
    assert expired_refresh_response.status_code == 401
    invalid_refresh = await client.post(
        f"{API_PREFIX}/users/auth/refresh",
        json={"refresh_token": "not-a-jwt"},
    )
    assert invalid_refresh.status_code == 401
    logout_missing = await client.post(
        f"{API_PREFIX}/users/auth/logout",
        json={"refresh_token": "missing-token"},
    )
    assert logout_missing.status_code == 204

    blocked = await client.post(
        f"{API_PREFIX}/users/{user_id}/block", headers=admin_headers
    )
    assert blocked.status_code == 200
    blocked_resource = await client.get(
        f"{API_PREFIX}/users/me/characters", headers=user_headers
    )
    assert blocked_resource.status_code == 403

    assert (
        await client.delete(
            f"{API_PREFIX}/users/{user_id}", headers=admin_headers
        )
    ).status_code == 204
    deleted_user = await client.get(
        f"{API_PREFIX}/users/me", headers=user_headers
    )
    assert deleted_user.status_code == 401


async def test_link_telegram_success_and_conflict(
    client: httpx.AsyncClient,
    login_user,
) -> None:
    alice_headers, _ = await login_user(3201, "Alice")
    bob_headers, _ = await login_user(3202, "Bob")

    linked = await client.post(
        f"{API_PREFIX}/users/me/link/telegram",
        headers=alice_headers,
        json={
            "id": 3203,
            "first_name": "Alice TG",
            "auth_date": 0,
            "hash": "a" * 64,
        },
    )
    assert linked.status_code == 200, linked.text
    assert linked.json()["telegram_id"] == 3203

    duplicate = await client.post(
        f"{API_PREFIX}/users/me/link/telegram",
        headers=bob_headers,
        json={
            "id": 3203,
            "first_name": "Alice TG",
            "auth_date": 0,
            "hash": "a" * 64,
        },
    )
    assert duplicate.status_code == 409


async def test_admin_update_user_and_conflicts(
    client: httpx.AsyncClient,
    admin_headers: dict[str, str],
) -> None:
    google_user = await client.post(
        f"{API_PREFIX}/users",
        headers=admin_headers,
        json={
            "first_name": "Google User",
            "google_sub": "google-edge-1",
            "google_email": "google-edge-1@example.com",
        },
    )
    assert google_user.status_code == 201, google_user.text
    user_id = google_user.json()["id"]

    duplicate_telegram = await client.post(
        f"{API_PREFIX}/users",
        headers=admin_headers,
        json={"first_name": "Dup", "telegram_id": 3301},
    )
    assert duplicate_telegram.status_code == 201
    duplicate = await client.post(
        f"{API_PREFIX}/users",
        headers=admin_headers,
        json={"first_name": "Dup 2", "telegram_id": 3301},
    )
    assert duplicate.status_code == 409
    duplicate_google = await client.post(
        f"{API_PREFIX}/users",
        headers=admin_headers,
        json={
            "first_name": "Dup Google",
            "google_sub": "google-edge-1",
        },
    )
    assert duplicate_google.status_code == 409

    updated = await client.patch(
        f"{API_PREFIX}/users/{user_id}",
        headers=admin_headers,
        json={"first_name": "Updated"},
    )
    assert updated.status_code == 200
    assert updated.json()["first_name"] == "Updated"
    missing = await client.patch(
        f"{API_PREFIX}/users/{uuid7()}",
        headers=admin_headers,
        json={"first_name": "Missing"},
    )
    assert missing.status_code == 404


async def test_admin_refresh_and_update_edges(
    client: httpx.AsyncClient,
    admin_headers: dict[str, str],
) -> None:
    me = await client.get(f"{API_PREFIX}/admins/me", headers=admin_headers)
    assert me.status_code == 200
    admin_id = me.json()["id"]
    provider = JwtProvider()
    expired_refresh = provider.create_refresh_token(
        {"sub": admin_id, "admin_id": admin_id},
        expires_delta=timedelta(seconds=-1),
    )
    assert (
        await client.post(
            f"{API_PREFIX}/admins/refresh",
            json={"refresh_token": expired_refresh},
        )
    ).status_code == 401
    assert (
        await client.post(
            f"{API_PREFIX}/admins/refresh",
            json={"refresh_token": "not-a-jwt"},
        )
    ).status_code == 401
    assert (
        await client.post(
            f"{API_PREFIX}/admins/logout",
            json={"refresh_token": "missing-token"},
        )
    ).status_code == 204

    moderator = await client.post(
        f"{API_PREFIX}/admins",
        headers=admin_headers,
        json={"username": "moderator", "password": "StrongPass2"},
    )
    assert moderator.status_code == 201
    moderator_id = moderator.json()["id"]

    duplicate = await client.patch(
        f"{API_PREFIX}/admins/{moderator_id}",
        headers=admin_headers,
        json={"username": "root"},
    )
    assert duplicate.status_code == 409
    missing = await client.patch(
        f"{API_PREFIX}/admins/{uuid7()}",
        headers=admin_headers,
        json={"username": "missing"},
    )
    assert missing.status_code == 404

    moderator_tokens = await client.post(
        f"{API_PREFIX}/admins/login",
        json={"username": "moderator", "password": "StrongPass2"},
    )
    assert moderator_tokens.status_code == 200
    moderator_refresh = moderator_tokens.json()["refresh_token"]
    updated = await client.patch(
        f"{API_PREFIX}/admins/{moderator_id}",
        headers=admin_headers,
        json={"password": "NewStrongPass3", "is_owner": True},
    )
    assert updated.status_code == 200
    assert updated.json()["is_owner"] is True
    assert (
        await client.post(
            f"{API_PREFIX}/admins/refresh",
            json={"refresh_token": moderator_refresh},
        )
    ).status_code == 401
    relogin = await client.post(
        f"{API_PREFIX}/admins/login",
        json={"username": "moderator", "password": "NewStrongPass3"},
    )
    assert relogin.status_code == 200
    new_me = await client.get(
        f"{API_PREFIX}/admins/me",
        headers=_auth(relogin.json()["access_token"]),
    )
    assert new_me.status_code == 200
    assert new_me.json()["is_owner"] is True
