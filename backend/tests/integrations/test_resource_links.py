from uuid import uuid7

import httpx

from adapters.api.main import API_PREFIX


async def test_user_create_rejects_foreign_references(
    client: httpx.AsyncClient,
    login_user,
    create_character,
    create_animation,
    create_live_setup,
) -> None:
    alice_cookies, _ = await login_user(1401, "Alice")
    bob_cookies, _ = await login_user(1402, "Bob")
    alice_character = await create_character(alice_cookies, name="Alice hero")
    alice_channel, alice_overlay, _ = await create_live_setup(
        alice_cookies, alice_character["id"]
    )
    bob_character = await create_character(bob_cookies, name="Bob hero")

    cross_character_payloads = [
        (
            f"{API_PREFIX}/users/me/animations",
            {
                "character_id": alice_character["id"],
                "name": "Foreign",
                "file_url": "https://cdn.example/foreign.glb",
            },
        ),
        (
            f"{API_PREFIX}/users/me/generations",
            {
                "type": "character",
                "character_id": alice_character["id"],
            },
        ),
        (
            f"{API_PREFIX}/users/me/overlays",
            {"character_id": alice_character["id"]},
        ),
        (
            f"{API_PREFIX}/users/me/live-triggers",
            {
                "character_id": alice_character["id"],
                "platform": "tiktok_live",
                "event_type": "gift",
                "event_key": "rose",
                "event_name": "Rose",
                "line": "Aww",
            },
        ),
    ]
    for path, payload in cross_character_payloads:
        response = await client.post(path, cookies=bob_cookies, json=payload)
        assert response.status_code == 404, (path, response.text)

    bob_channel_response = await client.post(
        f"{API_PREFIX}/users/me/live-channels",
        cookies=bob_cookies,
        json={
            "platform": "youtube",
            "external_channel_id": f"bob-channel-{uuid7()}",
        },
    )
    assert bob_channel_response.status_code == 201
    bob_channel = bob_channel_response.json()
    bob_overlay_response = await client.post(
        f"{API_PREFIX}/users/me/overlays",
        cookies=bob_cookies,
        json={"character_id": bob_character["id"]},
    )
    assert bob_overlay_response.status_code == 201
    bob_overlay = bob_overlay_response.json()

    bob_session_cross_channel = await client.post(
        f"{API_PREFIX}/users/me/stream-sessions",
        cookies=bob_cookies,
        json={
            "channel_id": alice_channel["id"],
            "overlay_id": bob_overlay["id"],
            "character_id": bob_character["id"],
            "platform": "tiktok_live",
        },
    )
    assert bob_session_cross_channel.status_code == 404
    bob_session_cross_overlay = await client.post(
        f"{API_PREFIX}/users/me/stream-sessions",
        cookies=bob_cookies,
        json={
            "channel_id": bob_channel["id"],
            "overlay_id": alice_overlay["id"],
            "character_id": bob_character["id"],
            "platform": "youtube",
        },
    )
    assert bob_session_cross_overlay.status_code == 404
    bob_session_own = await client.post(
        f"{API_PREFIX}/users/me/stream-sessions",
        cookies=bob_cookies,
        json={
            "channel_id": bob_channel["id"],
            "overlay_id": bob_overlay["id"],
            "character_id": bob_character["id"],
            "platform": "youtube",
        },
    )
    assert bob_session_own.status_code == 201


async def test_user_create_rejects_mismatched_owned_relations(
    client: httpx.AsyncClient,
    login_user,
    create_character,
    create_animation,
) -> None:
    bob_cookies, _ = await login_user(1501, "Bob")
    bob_character = await create_character(bob_cookies, name="Bob hero")
    bob_second_character = await create_character(
        bob_cookies, name="Bob second"
    )
    bob_animation = await create_animation(
        bob_cookies, bob_character["id"]
    )

    mismatch_trigger = await client.post(
        f"{API_PREFIX}/users/me/live-triggers",
        cookies=bob_cookies,
        json={
            "character_id": bob_second_character["id"],
            "platform": "tiktok_live",
            "event_type": "gift",
            "event_key": "rose",
            "event_name": "Rose",
            "animation_id": bob_animation["id"],
        },
    )
    assert mismatch_trigger.status_code == 422
    mismatch_generation = await client.post(
        f"{API_PREFIX}/users/me/generations",
        cookies=bob_cookies,
        json={
            "type": "animation",
            "character_id": bob_second_character["id"],
            "animation_id": bob_animation["id"],
        },
    )
    assert mismatch_generation.status_code == 422


async def test_update_rejects_foreign_or_mismatched_links(
    client: httpx.AsyncClient,
    login_user,
    create_character,
    create_animation,
) -> None:
    alice_cookies, _ = await login_user(1601, "Alice")
    bob_cookies, bob_id = await login_user(1602, "Bob")
    alice_character = await create_character(alice_cookies, name="Alice")
    alice_animation = await create_animation(
        alice_cookies, alice_character["id"]
    )
    bob_character = await create_character(bob_cookies, name="Bob one")
    bob_second_character = await create_character(
        bob_cookies, name="Bob two"
    )
    bob_animation = await create_animation(
        bob_cookies, bob_character["id"]
    )
    generation = await client.post(
        f"{API_PREFIX}/users/me/generations",
        cookies=bob_cookies,
        json={
            "type": "animation",
            "character_id": bob_character["id"],
            "animation_id": bob_animation["id"],
        },
    )
    assert generation.status_code == 201
    generation_id = generation.json()["id"]

    patch_spoof = await client.patch(
        f"{API_PREFIX}/users/me/characters/{bob_character['id']}",
        cookies=bob_cookies,
        json={"user_id": bob_id},
    )
    assert patch_spoof.status_code == 422
    patch_foreign_generation = await client.patch(
        f"{API_PREFIX}/users/me/generations/{generation_id}",
        cookies=bob_cookies,
        json={"character_id": alice_character["id"]},
    )
    assert patch_foreign_generation.status_code == 404
    patch_mismatch_generation = await client.patch(
        f"{API_PREFIX}/users/me/generations/{generation_id}",
        cookies=bob_cookies,
        json={
            "character_id": bob_second_character["id"],
            "animation_id": bob_animation["id"],
        },
    )
    assert patch_mismatch_generation.status_code == 422

    trigger = await client.post(
        f"{API_PREFIX}/users/me/live-triggers",
        cookies=bob_cookies,
        json={
            "character_id": bob_second_character["id"],
            "platform": "tiktok_live",
            "event_type": "gift",
            "event_key": "rose",
            "event_name": "Rose",
            "line": "Aww",
        },
    )
    assert trigger.status_code == 201
    trigger_id = trigger.json()["id"]
    patch_foreign_animation = await client.patch(
        f"{API_PREFIX}/users/me/live-triggers/{trigger_id}",
        cookies=bob_cookies,
        json={"animation_id": alice_animation["id"]},
    )
    assert patch_foreign_animation.status_code == 404
    patch_mismatch_animation = await client.patch(
        f"{API_PREFIX}/users/me/live-triggers/{trigger_id}",
        cookies=bob_cookies,
        json={"animation_id": bob_animation["id"]},
    )
    assert patch_mismatch_animation.status_code == 422

    animation_only_trigger = await client.post(
        f"{API_PREFIX}/users/me/live-triggers",
        cookies=bob_cookies,
        json={
            "character_id": bob_character["id"],
            "platform": "tiktok_live",
            "event_type": "gift",
            "event_key": "rose",
            "event_name": "Rose",
            "animation_id": bob_animation["id"],
        },
    )
    assert animation_only_trigger.status_code == 201
    clear_action = await client.patch(
        f"{API_PREFIX}/users/me/live-triggers/"
        f"{animation_only_trigger.json()['id']}",
        cookies=bob_cookies,
        json={"animation_id": None},
    )
    assert clear_action.status_code == 422


async def test_admin_create_rejects_cross_owner_links(
    client: httpx.AsyncClient,
    admin_cookies: dict[str, str],
    login_user,
    create_character,
) -> None:
    alice_cookies, _ = await login_user(1701, "Alice")
    bob_cookies, bob_id = await login_user(1702, "Bob")
    await create_character(bob_cookies, name="Bob")
    alice_character = await create_character(alice_cookies, name="Alice")

    overlay = await client.post(
        f"{API_PREFIX}/overlays",
        cookies=admin_cookies,
        json={
            "user_id": bob_id,
            "character_id": alice_character["id"],
        },
    )
    assert overlay.status_code == 404
