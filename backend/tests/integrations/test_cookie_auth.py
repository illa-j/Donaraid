import httpx
from fastapi import FastAPI

from adapters.api.main import API_PREFIX


def _set_cookie_names(response: httpx.Response) -> set[str]:
    return {
        header.split("=", 1)[0]
        for header in response.headers.get_list("set-cookie")
    }


async def test_login_sets_cookies_without_tokens_in_body(
    client: httpx.AsyncClient,
    app: FastAPI,
) -> None:
    response = await client.post(
        f"{API_PREFIX}/users/auth/telegram",
        json={
            "id": 4101,
            "first_name": "Cookie User",
            "auth_date": 0,
            "hash": "a" * 64,
        },
    )
    assert response.status_code == 204
    assert response.content == b""
    assert "access_token" not in response.headers.get(
        "set-cookie", ""
    ).lower().replace("donaraid_access", "")
    client.cookies.clear()

    names = _set_cookie_names(response)
    assert names == {
        "donaraid_access",
        "donaraid_refresh",
        "donaraid_csrf",
    }
    set_cookies = response.headers.get_list("set-cookie")
    access = next(
        header for header in set_cookies if header.startswith("donaraid_access=")
    )
    refresh = next(
        header for header in set_cookies if header.startswith("donaraid_refresh=")
    )
    csrf = next(
        header for header in set_cookies if header.startswith("donaraid_csrf=")
    )
    assert "HttpOnly" in access
    assert "HttpOnly" in refresh
    assert "HttpOnly" not in csrf
    assert "Path=/api/v1" in access
    assert "Path=/api/v1/users/auth" in refresh
    assert response.headers["cache-control"] == "no-store"
    assert "TokenResponseSchema" not in app.openapi()["components"]["schemas"]


async def test_user_and_admin_cookie_names_are_isolated(
    client: httpx.AsyncClient,
    admin_cookies: dict[str, str],
    login_user,
) -> None:
    user_cookies, _ = await login_user(4201, "Alice")
    assert set(admin_cookies) >= {
        "donaraid_admin_access",
        "donaraid_admin_refresh",
        "donaraid_csrf",
    }
    assert not {
        "donaraid_access",
        "donaraid_refresh",
    } & set(admin_cookies)
    assert not {
        "donaraid_admin_access",
        "donaraid_admin_refresh",
    } & set(user_cookies)

    assert (
        await client.get(f"{API_PREFIX}/users/me", cookies=admin_cookies)
    ).status_code == 401
    assert (
        await client.get(f"{API_PREFIX}/admins/me", cookies=user_cookies)
    ).status_code == 401
    assert (
        await client.get(f"{API_PREFIX}/users/me")
    ).status_code == 401
    assert (
        await client.get(
            f"{API_PREFIX}/users/me",
            headers={"Authorization": "Bearer ignored"},
        )
    ).status_code == 401


async def test_refresh_rotates_cookies_and_clears_on_failure(
    client: httpx.AsyncClient,
    login_user,
) -> None:
    cookies, _ = await login_user(4301, "Alice")
    refreshed = await client.post(
        f"{API_PREFIX}/users/auth/refresh", cookies=cookies
    )
    assert refreshed.status_code == 204
    new_cookies = dict(refreshed.cookies)
    client.cookies.clear()
    assert (
        new_cookies["donaraid_refresh"]
        != cookies["donaraid_refresh"]
    )

    reused = await client.post(
        f"{API_PREFIX}/users/auth/refresh", cookies=cookies
    )
    assert reused.status_code == 401
    assert "Max-Age=0" in " ".join(reused.headers.get_list("set-cookie"))
    assert reused.headers["cache-control"] == "no-store"

    missing = await client.post(f"{API_PREFIX}/users/auth/refresh")
    assert missing.status_code == 401
    assert "Max-Age=0" in " ".join(missing.headers.get_list("set-cookie"))


async def test_logout_clears_cookies_and_revokes_refresh(
    client: httpx.AsyncClient,
    login_user,
) -> None:
    cookies, _ = await login_user(4401, "Alice")
    logout = await client.post(
        f"{API_PREFIX}/users/auth/logout", cookies=cookies
    )
    assert logout.status_code == 204
    assert "Max-Age=0" in " ".join(logout.headers.get_list("set-cookie"))
    assert (
        await client.post(
            f"{API_PREFIX}/users/auth/refresh", cookies=cookies
        )
    ).status_code == 401


async def test_csrf_required_for_cookie_authenticated_mutations(
    raw_client: httpx.AsyncClient,
) -> None:
    login = await raw_client.post(
        f"{API_PREFIX}/users/auth/telegram",
        json={
            "id": 4501,
            "first_name": "Alice",
            "auth_date": 0,
            "hash": "a" * 64,
        },
    )
    assert login.status_code == 204
    cookies = dict(login.cookies)
    raw_client.cookies.clear()

    ok_get = await raw_client.get(
        f"{API_PREFIX}/users/me", cookies=cookies
    )
    assert ok_get.status_code == 200

    no_header = await raw_client.post(
        f"{API_PREFIX}/users/me/characters",
        cookies=cookies,
        json={
            "name": "Hero",
            "model_url": "https://cdn.example/model.glb",
        },
    )
    assert no_header.status_code == 403
    assert no_header.json()["detail"] == "Invalid CSRF token"

    wrong_header = await raw_client.post(
        f"{API_PREFIX}/users/me/characters",
        cookies=cookies,
        headers={"X-CSRF-Token": "wrong"},
        json={
            "name": "Hero",
            "model_url": "https://cdn.example/model.glb",
        },
    )
    assert wrong_header.status_code == 403

    valid = await raw_client.post(
        f"{API_PREFIX}/users/me/characters",
        cookies=cookies,
        headers={"X-CSRF-Token": cookies["donaraid_csrf"]},
        json={
            "name": "Hero",
            "model_url": "https://cdn.example/model.glb",
        },
    )
    assert valid.status_code == 201


async def test_cors_preflight_allows_configured_origin(
    client: httpx.AsyncClient,
) -> None:
    preflight = await client.options(
        f"{API_PREFIX}/users/me",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
            "Access-Control-Request-Headers": "X-CSRF-Token",
        },
    )
    assert preflight.status_code == 200
    assert (
        preflight.headers["access-control-allow-origin"]
        == "http://localhost:3000"
    )
    assert preflight.headers["access-control-allow-credentials"] == "true"

    disallowed = await client.options(
        f"{API_PREFIX}/users/me",
        headers={
            "Origin": "https://evil.example",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert disallowed.status_code == 400
