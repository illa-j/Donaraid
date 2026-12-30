import httpx

from adapters.api.main import API_PREFIX
from adapters.database import DatabaseManager
from adapters.database.repositories import OverlayRepository


async def test_user_crud_is_scoped_to_owner(
    client: httpx.AsyncClient,
    admin_cookies: dict[str, str],
    login_user,
    create_character,
    create_animation,
    create_live_setup,
    fund_user,
) -> None:
    alice_cookies, alice_id = await login_user(1201, "Alice")
    bob_cookies, bob_id = await login_user(1202, "Bob")
    await fund_user(alice_id, 1000)

    spoofed = await client.post(
        f"{API_PREFIX}/users/me/characters",
        cookies=alice_cookies,
        json={
            "user_id": bob_id,
            "name": "Spoof",
            "model_url": "https://cdn.example/model.glb",
        },
    )
    assert spoofed.status_code == 422

    alice_character = await create_character(alice_cookies, name="Alice hero")
    assert alice_character["user_id"] == alice_id
    alice_animation = await create_animation(alice_cookies, alice_character["id"])
    alice_collection_response = await client.post(
        f"{API_PREFIX}/users/me/collections",
        cookies=alice_cookies,
        json={"name": "Alice set"},
    )
    assert alice_collection_response.status_code == 201
    alice_collection = alice_collection_response.json()
    alice_generation_response = await client.post(
        f"{API_PREFIX}/users/me/generations",
        cookies=alice_cookies,
        json={
            "type": "character",
            "provider": "hunyuan",
            "prompt": "Alice hero",
            "input_image_url": "https://cdn.example/reference.png",
        },
    )
    assert alice_generation_response.status_code == 201
    alice_generation = alice_generation_response.json()
    assert alice_generation["user_id"] == alice_id
    (
        alice_channel,
        alice_overlay,
        alice_trigger,
    ) = await create_live_setup(alice_cookies, alice_character["id"])
    assert alice_overlay["channel_id"] == alice_channel["id"]
    assert alice_overlay["user_id"] == alice_id

    alice_resources = {
        "characters": alice_character,
        "animations": alice_animation,
        "collections": alice_collection,
        "live-channels": alice_channel,
        "overlays": alice_overlay,
        "live-triggers": alice_trigger,
    }
    patch_payloads = {
        "characters": {"name": "Stolen"},
        "animations": {"name": "Stolen"},
        "collections": {"name": "Stolen"},
        "live-channels": {"is_active": False},
        "overlays": {"is_active": False},
        "live-triggers": {"line": "Stolen"},
    }
    for resource, record in alice_resources.items():
        listing = await client.get(
            f"{API_PREFIX}/users/me/{resource}", cookies=alice_cookies
        )
        assert listing.status_code == 200
        assert [item["id"] for item in listing.json()] == [record["id"]]
        count = await client.get(
            f"{API_PREFIX}/users/me/{resource}/count",
            cookies=alice_cookies,
        )
        assert count.status_code == 200
        assert count.json() == 1
        bob_listing = await client.get(
            f"{API_PREFIX}/users/me/{resource}", cookies=bob_cookies
        )
        assert bob_listing.status_code == 200
        assert bob_listing.json() == []
        bob_count = await client.get(
            f"{API_PREFIX}/users/me/{resource}/count",
            cookies=bob_cookies,
        )
        assert bob_count.json() == 0
        assert (
            await client.get(
                f"{API_PREFIX}/users/me/{resource}/{record['id']}",
                cookies=bob_cookies,
            )
        ).status_code == 404
        assert (
            await client.patch(
                f"{API_PREFIX}/users/me/{resource}/{record['id']}",
                cookies=bob_cookies,
                json=patch_payloads[resource],
            )
        ).status_code == 404
        assert (
            await client.delete(
                f"{API_PREFIX}/users/me/{resource}/{record['id']}",
                cookies=bob_cookies,
            )
        ).status_code == 404

    generation_id = alice_generation["id"]
    assert (
        await client.get(f"{API_PREFIX}/users/me/generations", cookies=alice_cookies)
    ).json()[0]["id"] == generation_id
    assert (
        await client.get(
            f"{API_PREFIX}/users/me/generations/count", cookies=alice_cookies
        )
    ).json() == 1
    assert (
        await client.get(f"{API_PREFIX}/users/me/generations", cookies=bob_cookies)
    ).json() == []
    assert (
        await client.get(
            f"{API_PREFIX}/users/me/generations/{generation_id}",
            cookies=bob_cookies,
        )
    ).status_code == 404

    renamed = await client.patch(
        f"{API_PREFIX}/users/me/characters/{alice_character['id']}",
        cookies=alice_cookies,
        json={"name": "Alice renamed"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Alice renamed"

    deleted_collection = await client.delete(
        f"{API_PREFIX}/users/me/collections/{alice_collection['id']}",
        cookies=alice_cookies,
    )
    assert deleted_collection.status_code == 204
    assert (
        await client.get(
            f"{API_PREFIX}/users/me/collections/{alice_collection['id']}",
            cookies=alice_cookies,
        )
    ).status_code == 404

    bob_character = await create_character(bob_cookies, name="Bob hero")
    admin_characters = await client.get(
        f"{API_PREFIX}/characters", cookies=admin_cookies
    )
    assert admin_characters.status_code == 200
    assert {item["id"] for item in admin_characters.json()} == {
        alice_character["id"],
        bob_character["id"],
    }
    admin_private = await client.get(
        f"{API_PREFIX}/characters/{alice_character['id']}",
        cookies=admin_cookies,
    )
    assert admin_private.status_code == 200


async def test_overlay_token_rotation_is_scoped(
    client: httpx.AsyncClient,
    db: DatabaseManager,
    login_user,
    create_character,
) -> None:
    alice_cookies, _ = await login_user(1301, "Alice")
    bob_cookies, _ = await login_user(1302, "Bob")
    alice_character = await create_character(alice_cookies, name="Alice hero")
    bob_character = await create_character(bob_cookies, name="Bob hero")

    alice_channel = await client.post(
        f"{API_PREFIX}/users/me/live-channels",
        cookies=alice_cookies,
        json={"platform": "tiktok_live", "external_channel_id": "alice-channel"},
    )
    assert alice_channel.status_code == 201
    bob_channel = await client.post(
        f"{API_PREFIX}/users/me/live-channels",
        cookies=bob_cookies,
        json={"platform": "tiktok_live", "external_channel_id": "bob-channel"},
    )
    assert bob_channel.status_code == 201
    alice_overlay = await client.post(
        f"{API_PREFIX}/users/me/overlays",
        cookies=alice_cookies,
        json={
            "character_id": alice_character["id"],
            "channel_id": alice_channel.json()["id"],
        },
    )
    assert alice_overlay.status_code == 201
    old_overlay = alice_overlay.json()
    bob_overlay = await client.post(
        f"{API_PREFIX}/users/me/overlays",
        cookies=bob_cookies,
        json={
            "character_id": bob_character["id"],
            "channel_id": bob_channel.json()["id"],
        },
    )
    assert bob_overlay.status_code == 201

    rotated = await client.post(
        f"{API_PREFIX}/users/me/overlays/{old_overlay['id']}/rotate-token",
        cookies=alice_cookies,
    )
    assert rotated.status_code == 200
    assert rotated.json()["token"] != old_overlay["token"]
    assert (
        await client.post(
            f"{API_PREFIX}/users/me/overlays/{old_overlay['id']}/rotate-token",
            cookies=bob_cookies,
        )
    ).status_code == 404

    overlays = OverlayRepository(db)
    assert await overlays.find_by_token(old_overlay["token"]) is None
    current_overlay = await overlays.find_by_token(rotated.json()["token"])
    assert current_overlay is not None
    assert str(current_overlay.id) == old_overlay["id"]
