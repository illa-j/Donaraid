from uuid import uuid7

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.api.main import API_PREFIX
from adapters.database.repositories import WalletRepository
from adapters.tokens import JwtProvider


async def test_invalid_access_token_claims(
    client: httpx.AsyncClient,
) -> None:
    provider = JwtProvider()
    for payload in (
        {"sub": "x"},
        {"sub": "x", "admin_id": "not-a-uuid"},
        {"sub": "x", "admin_id": str(uuid7())},
    ):
        token = provider.create_access_token(payload)
        response = await client.get(
            f"{API_PREFIX}/admins/me",
            cookies={"donaraid_admin_access": token},
        )
        assert response.status_code == 401

    for payload in (
        {"sub": "x"},
        {"sub": "x", "user_id": "not-a-uuid"},
    ):
        token = provider.create_access_token(payload)
        response = await client.get(
            f"{API_PREFIX}/users/me",
            cookies={"donaraid_access": token},
        )
        assert response.status_code == 401


async def test_auth_and_missing_resource_error_edges(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    admin_cookies: dict[str, str],
    login_user,
) -> None:
    assert (
        await client.post(f"{API_PREFIX}/admins/refresh")
    ).status_code == 401

    moderator = await client.post(
        f"{API_PREFIX}/admins",
        cookies=admin_cookies,
        json={"username": "moderator", "password": "StrongPass2"},
    )
    assert moderator.status_code == 201
    moderator_login = await client.post(
        f"{API_PREFIX}/admins/login",
        json={"username": "moderator", "password": "StrongPass2"},
    )
    assert moderator_login.status_code == 204
    moderator_cookies = dict(moderator_login.cookies)
    client.cookies.clear()
    owner = await client.get(
        f"{API_PREFIX}/admins/me", cookies=admin_cookies
    )
    forbidden_update = await client.patch(
        f"{API_PREFIX}/admins/{owner.json()['id']}",
        cookies=moderator_cookies,
        json={"username": "stolen"},
    )
    assert forbidden_update.status_code == 403

    missing_id = uuid7()
    assert (
        await client.delete(
            f"{API_PREFIX}/users/{missing_id}", cookies=admin_cookies
        )
    ).status_code == 404
    assert (
        await client.post(
            f"{API_PREFIX}/users/{missing_id}/block", cookies=admin_cookies
        )
    ).status_code == 404
    assert (
        await client.post(
            f"{API_PREFIX}/users/{missing_id}/unblock", cookies=admin_cookies
        )
    ).status_code == 404

    assert (
        await client.patch(
            f"{API_PREFIX}/characters/{uuid7()}",
            cookies=admin_cookies,
            json={"name": "Missing"},
        )
    ).status_code == 404
    assert (
        await client.delete(
            f"{API_PREFIX}/characters/{uuid7()}", cookies=admin_cookies
        )
    ).status_code == 404

    user_cookies, user_id = await login_user(6101, "Alice")
    wallets = WalletRepository(db_session)
    wallet = await wallets.get_by_user_id(user_id)
    assert wallet is not None
    assert await wallets.delete(wallet.id) is True
    await db_session.commit()
    assert (
        await client.get(
            f"{API_PREFIX}/users/me/wallet", cookies=user_cookies
        )
    ).status_code == 404
