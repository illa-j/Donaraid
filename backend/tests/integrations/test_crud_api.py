from uuid import uuid7

import httpx
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.api.main import API_PREFIX
from adapters.database.repositories import (
    AdminRepository,
    WalletRepository,
)
from domain.entities import Admin

RESOURCE_PREFIXES = [
    "admins",
    "animations",
    "characters",
    "collections",
    "generations",
    "live-channels",
    "live-events",
    "live-triggers",
    "overlays",
    "payments",
    "stream-sessions",
    "transactions",
    "users",
    "wallets",
]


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


def test_openapi_contains_all_crud_routes(app: FastAPI) -> None:
    paths = set(app.openapi()["paths"])
    for resource in RESOURCE_PREFIXES:
        base = f"{API_PREFIX}/{resource}"
        assert base in paths
        assert f"{base}/count" in paths
        assert f"{base}/{{record_id}}" in paths


async def test_all_resource_routes_create_and_read(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    admin = await _create_admin(db_session)
    admin_tokens = await _login_admin(client)
    admin_headers = _auth(admin_tokens["access_token"])

    user_response = await client.post(
        f"{API_PREFIX}/users",
        headers=admin_headers,
        json={"first_name": "Alice", "telegram_id": 1001},
    )
    assert user_response.status_code == 201, user_response.text
    user_id = user_response.json()["id"]
    wallet = await WalletRepository(db_session).get_by_user_id(user_id)
    assert wallet is not None
    wallet_id = str(wallet.id)

    payment_response = await client.post(
        f"{API_PREFIX}/payments",
        headers=admin_headers,
        json={
            "user_id": user_id,
            "credits": 100,
            "stars_amount": 150,
            "payload": "payload-1",
        },
    )
    assert payment_response.status_code == 201
    payment_id = payment_response.json()["id"]

    transaction_response = await client.post(
        f"{API_PREFIX}/transactions",
        headers=admin_headers,
        json={
            "wallet_id": wallet_id,
            "type": "top_up",
            "amount": 100,
            "balance_after": 100,
            "payment_id": payment_id,
        },
    )
    assert transaction_response.status_code == 201

    character_response = await client.post(
        f"{API_PREFIX}/characters",
        headers=admin_headers,
        json={
            "user_id": user_id,
            "name": "Hero",
            "model_url": "https://cdn.example/model.glb",
        },
    )
    assert character_response.status_code == 201
    character_id = character_response.json()["id"]

    animation_response = await client.post(
        f"{API_PREFIX}/animations",
        headers=admin_headers,
        json={
            "character_id": character_id,
            "name": "Wave",
            "file_url": "https://cdn.example/wave.glb",
        },
    )
    assert animation_response.status_code == 201
    animation_id = animation_response.json()["id"]

    collection_response = await client.post(
        f"{API_PREFIX}/collections",
        headers=admin_headers,
        json={"user_id": user_id, "name": "Favorites"},
    )
    assert collection_response.status_code == 201

    generation_response = await client.post(
        f"{API_PREFIX}/generations",
        headers=admin_headers,
        json={
            "user_id": user_id,
            "type": "character",
            "character_id": character_id,
            "animation_id": animation_id,
            "credits_spent": 10,
        },
    )
    assert generation_response.status_code == 201
    generation_id = generation_response.json()["id"]
    assert generation_response.json()["status"] == "pending"

    channel_response = await client.post(
        f"{API_PREFIX}/live-channels",
        headers=admin_headers,
        json={
            "user_id": user_id,
            "platform": "tiktok_live",
            "external_channel_id": "channel-1",
        },
    )
    assert channel_response.status_code == 201
    channel_id = channel_response.json()["id"]

    overlay_response = await client.post(
        f"{API_PREFIX}/overlays",
        headers=admin_headers,
        json={"user_id": user_id, "character_id": character_id},
    )
    assert overlay_response.status_code == 201
    overlay = overlay_response.json()
    overlay_id = overlay["id"]
    assert len(overlay["token"]) >= 32

    session_response = await client.post(
        f"{API_PREFIX}/stream-sessions",
        headers=admin_headers,
        json={
            "user_id": user_id,
            "channel_id": channel_id,
            "overlay_id": overlay_id,
            "character_id": character_id,
            "platform": "tiktok_live",
        },
    )
    assert session_response.status_code == 201
    session_id = session_response.json()["id"]

    trigger_response = await client.post(
        f"{API_PREFIX}/live-triggers",
        headers=admin_headers,
        json={
            "user_id": user_id,
            "character_id": character_id,
            "platform": "tiktok_live",
            "event_type": "gift",
            "event_key": "rose",
            "event_name": "Rose",
            "animation_id": animation_id,
            "line": "Aww!",
        },
    )
    assert trigger_response.status_code == 201
    trigger_id = trigger_response.json()["id"]

    event_response = await client.post(
        f"{API_PREFIX}/live-events",
        headers=admin_headers,
        json={
            "session_id": session_id,
            "platform": "tiktok_live",
            "event_type": "gift",
            "event_key": "rose",
            "event_name": "Rose",
            "trigger_id": trigger_id,
            "quantity": 1,
            "coin_value": 1,
        },
    )
    assert event_response.status_code == 201
    event_id = event_response.json()["id"]

    resources = {
        "admins": str(admin.id),
        "users": user_id,
        "wallets": wallet_id,
        "payments": payment_id,
        "transactions": transaction_response.json()["id"],
        "characters": character_id,
        "animations": animation_id,
        "collections": collection_response.json()["id"],
        "generations": generation_id,
        "live-channels": channel_id,
        "overlays": overlay_id,
        "stream-sessions": session_id,
        "live-triggers": trigger_id,
        "live-events": event_id,
    }
    for resource, record_id in resources.items():
        response = await client.get(
            f"{API_PREFIX}/{resource}/{record_id}",
            headers=admin_headers,
        )
        assert response.status_code == 200, (resource, response.text)
        count_response = await client.get(
            f"{API_PREFIX}/{resource}/count",
            headers=admin_headers,
        )
        assert count_response.status_code == 200
        assert count_response.json() >= 1

    deleted = await client.delete(
        f"{API_PREFIX}/live-events/{event_id}", headers=admin_headers
    )
    assert deleted.status_code == 204
    missing = await client.get(
        f"{API_PREFIX}/live-events/{event_id}", headers=admin_headers
    )
    assert missing.status_code == 404


async def test_generic_crud_route_permissions(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    await _create_admin(db_session)
    admin_tokens = await _login_admin(client)
    admin_headers = _auth(admin_tokens["access_token"])

    user_login = await client.post(
        f"{API_PREFIX}/users/auth/telegram",
        json={
            "id": 9009,
            "first_name": "User",
            "auth_date": 0,
            "hash": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
        },
    )
    user_headers = _auth(user_login.json()["access_token"])

    assert (await client.get(f"{API_PREFIX}/characters")).status_code == 401
    assert (
        await client.get(
            f"{API_PREFIX}/characters", headers=user_headers
        )
    ).status_code == 401
    assert (
        await client.get(f"{API_PREFIX}/characters", headers=admin_headers)
    ).status_code == 200
    assert (
        await client.get(f"{API_PREFIX}/users/me/characters")
    ).status_code == 401
    assert (
        await client.get(
            f"{API_PREFIX}/users/me/characters", headers=user_headers
        )
    ).status_code == 200
    assert (
        await client.get(f"{API_PREFIX}/wallets", headers=user_headers)
    ).status_code == 401
    assert (
        await client.get(f"{API_PREFIX}/wallets", headers=admin_headers)
    ).status_code == 200
    assert (
        await client.get(f"{API_PREFIX}/payments")
    ).status_code == 401
    assert (
        await client.get(f"{API_PREFIX}/transactions", headers=user_headers)
    ).status_code == 401
    assert (
        await client.get(f"{API_PREFIX}/live-events", headers=user_headers)
    ).status_code == 401

