import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.api.main import API_PREFIX
from adapters.database.repositories import OverlayRepository


async def test_user_crud_is_scoped_to_owner(
    client: httpx.AsyncClient,
    admin_headers: dict[str, str],
    login_user,
    create_character,
    create_animation,
    create_live_setup,
) -> None:
    alice_headers, alice_id = await login_user(1201, "Alice")
    bob_headers, bob_id = await login_user(1202, "Bob")

    spoofed = await client.post(
        f"{API_PREFIX}/users/me/characters",
        headers=alice_headers,
        json={
            "user_id": bob_id,
            "name": "Spoof",
            "model_url": "https://cdn.example/model.glb",
        },
    )
    assert spoofed.status_code == 422

    alice_character = await create_character(alice_headers, name="Alice hero")
    assert alice_character["user_id"] == alice_id
    alice_animation = await create_animation(
        alice_headers, alice_character["id"]
    )
    alice_collection_response = await client.post(
        f"{API_PREFIX}/users/me/collections",
        headers=alice_headers,
        json={"name": "Alice set"},
    )
    assert alice_collection_response.status_code == 201
    alice_collection = alice_collection_response.json()
    alice_generation_response = await client.post(
        f"{API_PREFIX}/users/me/generations",
        headers=alice_headers,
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
    ) = await create_live_setup(alice_headers, alice_character["id"])
    alice_session_response = await client.post(
        f"{API_PREFIX}/users/me/stream-sessions",
        headers=alice_headers,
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
            f"{API_PREFIX}/users/me/{resource}", headers=alice_headers
        )
        assert listing.status_code == 200
        assert [item["id"] for item in listing.json()] == [record["id"]]
        count = await client.get(
            f"{API_PREFIX}/users/me/{resource}/count",
            headers=alice_headers,
        )
        assert count.status_code == 200
        assert count.json() == 1
        bob_listing = await client.get(
            f"{API_PREFIX}/users/me/{resource}", headers=bob_headers
        )
        assert bob_listing.status_code == 200
        assert bob_listing.json() == []
        bob_count = await client.get(
            f"{API_PREFIX}/users/me/{resource}/count",
            headers=bob_headers,
        )
        assert bob_count.json() == 0
        assert (
            await client.get(
                f"{API_PREFIX}/users/me/{resource}/{record['id']}",
                headers=bob_headers,
            )
        ).status_code == 404
        assert (
            await client.patch(
                f"{API_PREFIX}/users/me/{resource}/{record['id']}",
                headers=bob_headers,
                json=patch_payloads[resource],
            )
        ).status_code == 404
        assert (
            await client.delete(
                f"{API_PREFIX}/users/me/{resource}/{record['id']}",
                headers=bob_headers,
            )
        ).status_code == 404

    renamed = await client.patch(
        f"{API_PREFIX}/users/me/characters/{alice_character['id']}",
        headers=alice_headers,
        json={"name": "Alice renamed"},
    )
    assert renamed.status_code == 200
    assert renamed.json()["name"] == "Alice renamed"

    deleted_collection = await client.delete(
        f"{API_PREFIX}/users/me/collections/{alice_collection['id']}",
        headers=alice_headers,
    )
    assert deleted_collection.status_code == 204
    assert (
        await client.get(
            f"{API_PREFIX}/users/me/collections/{alice_collection['id']}",
            headers=alice_headers,
        )
    ).status_code == 404

    bob_character = await create_character(bob_headers, name="Bob hero")
    admin_characters = await client.get(
        f"{API_PREFIX}/characters", headers=admin_headers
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
        headers=admin_headers,
    )
    assert admin_private.status_code == 200


async def test_overlay_token_rotation_is_scoped(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    login_user,
    create_character,
) -> None:
    alice_headers, _ = await login_user(1301, "Alice")
    bob_headers, _ = await login_user(1302, "Bob")
    alice_character = await create_character(alice_headers, name="Alice hero")
    bob_character = await create_character(bob_headers, name="Bob hero")

    alice_overlay = await client.post(
        f"{API_PREFIX}/users/me/overlays",
        headers=alice_headers,
        json={"character_id": alice_character["id"]},
    )
    assert alice_overlay.status_code == 201
    old_overlay = alice_overlay.json()
    bob_overlay = await client.post(
        f"{API_PREFIX}/users/me/overlays",
        headers=bob_headers,
        json={"character_id": bob_character["id"]},
    )
    assert bob_overlay.status_code == 201

    rotated = await client.post(
        f"{API_PREFIX}/users/me/overlays/{old_overlay['id']}/rotate-token",
        headers=alice_headers,
    )
    assert rotated.status_code == 200
    assert rotated.json()["token"] != old_overlay["token"]
    assert (
        await client.post(
            f"{API_PREFIX}/users/me/overlays/{old_overlay['id']}/rotate-token",
            headers=bob_headers,
        )
    ).status_code == 404

    overlays = OverlayRepository(db_session)
    assert await overlays.find_by_token(old_overlay["token"]) is None
    current_overlay = await overlays.find_by_token(rotated.json()["token"])
    assert current_overlay is not None
    assert str(current_overlay.id) == old_overlay["id"]
