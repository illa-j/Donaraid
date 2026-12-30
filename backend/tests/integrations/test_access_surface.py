import httpx

from adapters.api.main import API_PREFIX

USER_RESOURCES = [
    "characters",
    "animations",
    "collections",
    "generations",
    "live-channels",
    "overlays",
    "stream-sessions",
    "live-triggers",
]


async def test_admin_routes_and_user_routes_are_separated(
    client: httpx.AsyncClient,
    admin_cookies: dict[str, str],
    login_user,
) -> None:
    user_cookies, _ = await login_user(1001, "Alice")

    for resource in USER_RESOURCES:
        admin_path = f"{API_PREFIX}/{resource}"
        me_path = f"{API_PREFIX}/users/me/{resource}"
        assert (await client.get(admin_path)).status_code == 401
        assert (
            await client.get(admin_path, cookies=user_cookies)
        ).status_code == 401
        assert (
            await client.get(admin_path, cookies=admin_cookies)
        ).status_code == 200
        assert (await client.get(me_path)).status_code == 401
        assert (
            await client.get(me_path, cookies=admin_cookies)
        ).status_code == 401
        assert (
            await client.get(me_path, cookies=user_cookies)
        ).status_code == 200

    public_paths = [
        f"{API_PREFIX}/public/characters",
        f"{API_PREFIX}/public/collections",
    ]
    for path in public_paths:
        assert (await client.get(path)).status_code == 200
