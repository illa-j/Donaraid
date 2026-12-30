from uuid import UUID

import httpx

from adapters.api.main import API_PREFIX


async def test_user_live_events_are_scoped_to_owner(
    client: httpx.AsyncClient,
    admin_cookies: dict[str, str],
    login_user,
    create_character,
    create_animation,
    create_live_setup,
) -> None:
    alice_cookies, alice_id = await login_user(5301, "Alice")
    bob_cookies, _ = await login_user(5302, "Bob")
    alice_character = await create_character(alice_cookies, name="Alice")
    await create_animation(alice_cookies, alice_character["id"])
    channel, overlay, trigger = await create_live_setup(
        alice_cookies, alice_character["id"]
    )
    session = await client.post(
        f"{API_PREFIX}/users/me/stream-sessions",
        cookies=alice_cookies,
        json={
            "channel_id": channel["id"],
            "overlay_id": overlay["id"],
            "character_id": alice_character["id"],
            "platform": "tiktok_live",
        },
    )
    assert session.status_code == 201
    session_id = session.json()["id"]

    event_response = await client.post(
        f"{API_PREFIX}/live-events",
        cookies=admin_cookies,
        json={
            "session_id": session_id,
            "platform": "tiktok_live",
            "event_type": "gift",
            "event_key": "rose",
            "event_name": "Rose",
            "trigger_id": trigger["id"],
            "quantity": 1,
        },
    )
    assert event_response.status_code == 201
    event = event_response.json()

    alice_events = await client.get(
        f"{API_PREFIX}/users/me/live-events", cookies=alice_cookies
    )
    assert alice_events.status_code == 200
    assert [item["id"] for item in alice_events.json()] == [event["id"]]
    count = await client.get(
        f"{API_PREFIX}/users/me/live-events/count", cookies=alice_cookies
    )
    assert count.json() == 1
    filtered = await client.get(
        f"{API_PREFIX}/users/me/live-events",
        cookies=alice_cookies,
        params={"session_id": session_id, "event_type": "gift"},
    )
    assert filtered.status_code == 200
    assert [item["id"] for item in filtered.json()] == [event["id"]]
    empty_filter = await client.get(
        f"{API_PREFIX}/users/me/live-events",
        cookies=alice_cookies,
        params={"status": "played"},
    )
    assert empty_filter.json() == []
    single = await client.get(
        f"{API_PREFIX}/users/me/live-events/{event['id']}",
        cookies=alice_cookies,
    )
    assert single.status_code == 200
    assert single.json()["id"] == event["id"]

    nested = await client.get(
        f"{API_PREFIX}/users/me/stream-sessions/{session_id}/events",
        cookies=alice_cookies,
    )
    assert nested.status_code == 200
    assert [item["id"] for item in nested.json()] == [event["id"]]

    assert (
        await client.get(
            f"{API_PREFIX}/users/me/live-events", cookies=bob_cookies
        )
    ).json() == []
    assert (
        await client.get(
            f"{API_PREFIX}/users/me/live-events/{event['id']}",
            cookies=bob_cookies,
        )
    ).status_code == 404
    assert (
        await client.get(
            f"{API_PREFIX}/users/me/stream-sessions/{session_id}/events",
            cookies=bob_cookies,
        )
    ).status_code == 404
    assert (
        await client.get(f"{API_PREFIX}/users/me/live-events")
    ).status_code == 401


async def test_public_overlay_by_token(
    client: httpx.AsyncClient,
    login_user,
    create_character,
    create_animation,
    create_live_setup,
) -> None:
    alice_cookies, _ = await login_user(5401, "Alice")
    character = await create_character(alice_cookies, name="Hero")
    animation = await create_animation(alice_cookies, character["id"])
    _, overlay, _ = await create_live_setup(alice_cookies, character["id"])

    public = await client.get(
        f"{API_PREFIX}/public/overlays/{overlay['token']}"
    )
    assert public.status_code == 200
    payload = public.json()
    assert payload["id"] == overlay["id"]
    assert payload["character_id"] == character["id"]
    assert payload["character"]["id"] == character["id"]
    assert [item["id"] for item in payload["animations"]] == [animation["id"]]
    assert "user_id" not in payload
    assert (
        await client.get(f"{API_PREFIX}/public/overlays/missing-token")
    ).status_code == 404

    disabled = await client.patch(
        f"{API_PREFIX}/users/me/overlays/{overlay['id']}",
        cookies=alice_cookies,
        json={"is_active": False},
    )
    assert disabled.status_code == 200
    assert (
        await client.get(
            f"{API_PREFIX}/public/overlays/{overlay['token']}"
        )
    ).status_code == 404
