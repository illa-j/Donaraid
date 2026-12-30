import httpx

from adapters.api.main import API_PREFIX


async def test_user_can_update_and_delete_own_resources(
    client: httpx.AsyncClient,
    login_user,
    create_character,
    create_animation,
    create_live_setup,
) -> None:
    cookies, _ = await login_user(1801, "Alice")
    character = await create_character(cookies, name="Hero")
    animation = await create_animation(cookies, character["id"])
    collection = await client.post(
        f"{API_PREFIX}/users/me/collections",
        cookies=cookies,
        json={"name": "Favorites"},
    )
    assert collection.status_code == 201
    generation = await client.post(
        f"{API_PREFIX}/users/me/generations",
        cookies=cookies,
        json={
            "type": "animation",
            "character_id": character["id"],
            "animation_id": animation["id"],
        },
    )
    assert generation.status_code == 201
    channel, overlay, trigger = await create_live_setup(
        cookies, character["id"]
    )
    session = await client.post(
        f"{API_PREFIX}/users/me/stream-sessions",
        cookies=cookies,
        json={
            "channel_id": channel["id"],
            "overlay_id": overlay["id"],
            "character_id": character["id"],
            "platform": "tiktok_live",
        },
    )
    assert session.status_code == 201

    records = {
        "characters": (character["id"], {"name": "Hero 2"}),
        "animations": (animation["id"], {"name": "Wave 2"}),
        "collections": (collection.json()["id"], {"name": "Favorites 2"}),
        "generations": (generation.json()["id"], {"prompt": "Updated"}),
        "live-channels": (channel["id"], {"is_active": False}),
        "overlays": (overlay["id"], {"is_active": False}),
        "stream-sessions": (
            session.json()["id"],
            {"title": "Updated stream"},
        ),
        "live-triggers": (trigger["id"], {"line": "Updated line"}),
    }
    for resource, (record_id, patch) in records.items():
        updated = await client.patch(
            f"{API_PREFIX}/users/me/{resource}/{record_id}",
            cookies=cookies,
            json=patch,
        )
        assert updated.status_code == 200, (resource, updated.text)

    delete_order = [
        "animations",
        "stream-sessions",
        "live-triggers",
        "overlays",
        "live-channels",
        "collections",
        "generations",
        "characters",
    ]
    for resource in delete_order:
        record_id = records[resource][0]
        deleted = await client.delete(
            f"{API_PREFIX}/users/me/{resource}/{record_id}",
            cookies=cookies,
        )
        assert deleted.status_code == 204, (resource, deleted.text)
        assert (
            await client.get(
                f"{API_PREFIX}/users/me/{resource}/{record_id}",
                cookies=cookies,
            )
        ).status_code == 404
        assert (
            await client.delete(
                f"{API_PREFIX}/users/me/{resource}/{record_id}",
                cookies=cookies,
            )
        ).status_code == 404
