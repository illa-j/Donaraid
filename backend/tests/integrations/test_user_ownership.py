import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.api.main import API_PREFIX
from adapters.database.repositories import OverlayRepository


async def test_user_crud_is_scoped_to_owner(
    client: httpx.AsyncClient,
    admin_cookies: dict[str, str],
    login_user,
    create_character,
    create_animation,
    create_live_setup,
) -> None:
    alice_cookies, alice_id = await login_user(1201, "Alice")
    bob_cookies, bob_id = await login_user(1202, "Bob")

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
    alice_animation = await create_animation(
        alice_cookies, alice_character["id"]
    )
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
            "character_id": alice_character["id"],
            "animation_id": alice_animation["id"],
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
    alice_session_response = await client.post(
        f"{API_PREFIX}/users/me/stream-sessions",
        cookies=alice_cookies,
        json={
            "channel_id": alice_channel["id"],
            "overlay_id": alice_overlay["id"],
            "character_id": alice_character["id"],
            "platform": "tiktok_live",
        },
    )
    assert alice_session_response.status_code == 201
    alice_session = alice_session_response.json()
    assert alice_session["user_id"] == alice_id

    alice_resources = {
        "characters": alice_character,
        "animations": alice_animation,
        "collections": alice_collection,
        "generations": alice_generation,
        "live-channels": alice_channel,
        "overlays": alice_overlay,
        "stream-sessions": alice_session,
        "live-triggers": alice_trigger,
    }
    patch_payloads = {
        "characters": {"name": "Stolen"},
        "animations": {"name": "Stolen"},
        "collections": {"name": "Stolen"},
        "generations": {"prompt": "Stolen"},
        "live-channels": {"is_active": False},
        "overlays": {"is_active": False},
        "stream-sessions": {"title": "Stolen"},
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
    assert {
        item["id"] for item in admin_characters.json()
    } == {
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
    db_session: AsyncSession,
    login_user,
    create_character,
) -> None:
    alice_cookies, _ = await login_user(1301, "Alice")
    bob_cookies, _ = await login_user(1302, "Bob")
    alice_character = await create_character(alice_cookies, name="Alice hero")
    bob_character = await create_character(bob_cookies, name="Bob hero")

    alice_overlay = await client.post(
        f"{API_PREFIX}/users/me/overlays",
        cookies=alice_cookies,
        json={"character_id": alice_character["id"]},
    )
    assert alice_overlay.status_code == 201
    old_overlay = alice_overlay.json()
    bob_overlay = await client.post(
        f"{API_PREFIX}/users/me/overlays",
        cookies=bob_cookies,
        json={"character_id": bob_character["id"]},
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

    overlays = OverlayRepository(db_session)
    assert await overlays.find_by_token(old_overlay["token"]) is None
    current_overlay = await overlays.find_by_token(rotated.json()["token"])
    assert current_overlay is not None
    assert str(current_overlay.id) == old_overlay["id"]
