from uuid import uuid7

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.api.main import API_PREFIX
from adapters.database.repositories import AdminRepository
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


async def test_admin_auth_lifecycle(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    admin = await _create_admin(db_session)

    bad_login = await client.post(
        f"{API_PREFIX}/admins/login",
        json={"username": "root", "password": "wrong"},
    )
    assert bad_login.status_code == 401

    cookies = await _login_admin(client)
    assert "donaraid_admin_access" in cookies
    assert "donaraid_admin_refresh" in cookies
    assert "donaraid_csrf" in cookies

    me = await client.get(
        f"{API_PREFIX}/admins/me", cookies=cookies
    )
    assert me.status_code == 200
    assert me.json()["id"] == str(admin.id)
    assert "hashed_password" not in me.json()

    anonymous_me = await client.get(f"{API_PREFIX}/admins/me")
    assert anonymous_me.status_code == 401
    invalid_me = await client.get(
        f"{API_PREFIX}/admins/me",
        cookies={"donaraid_admin_access": "not-a-token"},
    )
    assert invalid_me.status_code == 401
    assert invalid_me.json()["detail"] == "Invalid token"

    refreshed = await client.post(
        f"{API_PREFIX}/admins/refresh", cookies=cookies
    )
    assert refreshed.status_code == 204
    new_cookies = dict(refreshed.cookies)
    client.cookies.clear()
    assert (
        new_cookies["donaraid_admin_refresh"]
        != cookies["donaraid_admin_refresh"]
    )

    reused = await client.post(
        f"{API_PREFIX}/admins/refresh", cookies=cookies
    )
    assert reused.status_code == 401
    after_reuse = await client.post(
        f"{API_PREFIX}/admins/refresh", cookies=new_cookies
    )
    assert after_reuse.status_code == 401

    cookies = await _login_admin(client)
    logout = await client.post(
        f"{API_PREFIX}/admins/logout", cookies=cookies
    )
    assert logout.status_code == 204
    assert "Max-Age=0" in logout.headers.get("set-cookie", "") or (
        "donaraid_admin_refresh" in logout.headers.get("set-cookie", "")
    )
    logged_out_refresh = await client.post(
        f"{API_PREFIX}/admins/refresh", cookies=cookies
    )
    assert logged_out_refresh.status_code == 401


async def test_admin_change_password_and_management(
    client: httpx.AsyncClient, db_session: AsyncSession
) -> None:
    owner = await _create_admin(db_session)
    owner_cookies = await _login_admin(client)

    wrong_password = await client.post(
        f"{API_PREFIX}/admins/change-password",
        cookies=owner_cookies,
        json={
            "current_password": "wrong",
            "new_password": "NewStrongPass1",
        },
    )
    assert wrong_password.status_code == 401

    changed = await client.post(
        f"{API_PREFIX}/admins/change-password",
        cookies=owner_cookies,
        json={
            "current_password": "StrongPass1",
            "new_password": "NewStrongPass1",
        },
    )
    assert changed.status_code == 204
    assert (
        await client.post(
            f"{API_PREFIX}/admins/login",
            json={"username": "root", "password": "StrongPass1"},
        )
    ).status_code == 401
    old_refresh = await client.post(
        f"{API_PREFIX}/admins/refresh", cookies=owner_cookies
    )
    assert old_refresh.status_code == 401
    owner_cookies = await _login_admin(client, password="NewStrongPass1")

    created = await client.post(
        f"{API_PREFIX}/admins",
        cookies=owner_cookies,
        json={"username": "moderator", "password": "StrongPass2"},
    )
    assert created.status_code == 201
    moderator = created.json()
    assert "hashed_password" not in moderator

    duplicate = await client.post(
        f"{API_PREFIX}/admins",
        cookies=owner_cookies,
        json={"username": "moderator", "password": "StrongPass2"},
    )
    assert duplicate.status_code == 409

    weak = await client.post(
        f"{API_PREFIX}/admins",
        cookies=owner_cookies,
        json={"username": "weakling", "password": "weak"},
    )
    assert weak.status_code == 422

    listing = await client.get(f"{API_PREFIX}/admins", cookies=owner_cookies)
    assert listing.status_code == 200
    assert {item["username"] for item in listing.json()} == {"root", "moderator"}
    count = await client.get(f"{API_PREFIX}/admins/count", cookies=owner_cookies)
    assert count.json() == 2

    moderator_cookies = await _login_admin(
        client, username="moderator", password="StrongPass2"
    )
    forbidden_create = await client.post(
        f"{API_PREFIX}/admins",
        cookies=moderator_cookies,
        json={"username": "nope", "password": "StrongPass3"},
    )
    assert forbidden_create.status_code == 403
    forbidden_list = await client.get(
        f"{API_PREFIX}/admins", cookies=moderator_cookies
    )
    assert forbidden_list.status_code == 403
    forbidden_other = await client.get(
        f"{API_PREFIX}/admins/{owner.id}", cookies=moderator_cookies
    )
    assert forbidden_other.status_code == 403
    self_patch = await client.patch(
        f"{API_PREFIX}/admins/{moderator['id']}",
        cookies=moderator_cookies,
        json={"username": "moderator-2"},
    )
    assert self_patch.status_code == 200
    assert self_patch.json()["username"] == "moderator-2"
    promote_self = await client.patch(
        f"{API_PREFIX}/admins/{moderator['id']}",
        cookies=moderator_cookies,
        json={"is_owner": True},
    )
    assert promote_self.status_code == 403

    delete_self = await client.delete(
        f"{API_PREFIX}/admins/{owner.id}", cookies=owner_cookies
    )
    assert delete_self.status_code == 403
    delete_other = await client.delete(
        f"{API_PREFIX}/admins/{moderator['id']}", cookies=owner_cookies
    )
    assert delete_other.status_code == 204
    delete_missing = await client.delete(
        f"{API_PREFIX}/admins/{moderator['id']}", cookies=owner_cookies
    )
    assert delete_missing.status_code == 404
