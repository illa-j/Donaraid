import httpx

from adapters.api.main import API_PREFIX


async def test_user_live_events_ingest_and_are_scoped_to_owner(
    client: httpx.AsyncClient,
    login_user,
    create_character,
    create_animation,
    create_live_setup,
) -> None:
    alice_cookies, _ = await login_user(5301, "Alice")
    bob_cookies, _ = await login_user(5302, "Bob")
    alice_character = await create_character(alice_cookies, name="Alice")
    await create_animation(alice_cookies, alice_character["id"])
    _channel, overlay, _trigger = await create_live_setup(
        alice_cookies, alice_character["id"]
    )
    token = overlay["ingest_token"]
    assert token
    event_payload = {
        "event_id": "tiktok-event-1",
        "type": "gift",
        "event_key": "  ROSE  ",
        "event_name": "Rose",
        "quantity": 1,
        "coin_value": 1,
    }

    unauthorized = await client.post(
        f"{API_PREFIX}/live/ingest",
        headers={"X-Ingest-Token": "wrong-token"},
        json=event_payload,
    )
    assert unauthorized.status_code == 401

    event_response = await client.post(
        f"{API_PREFIX}/live/ingest",
        headers={"X-Ingest-Token": token},
        json=event_payload,
    )
    assert event_response.status_code == 202, event_response.text
    ingested = event_response.json()
    assert ingested["duplicate"] is False
    assert ingested["actions_created"] == 1
    assert ingested["status"] == "queued"
    event_id = ingested["event_id"]

    duplicate = await client.post(
        f"{API_PREFIX}/live/ingest",
        headers={"X-Ingest-Token": token},
        json=event_payload,
    )
    assert duplicate.status_code == 202
    assert duplicate.json()["duplicate"] is True
    assert duplicate.json()["actions_created"] == 0
    assert duplicate.json()["event_id"] == event_id

    alice_events = await client.get(
        f"{API_PREFIX}/users/me/live-events", cookies=alice_cookies
    )
    assert alice_events.status_code == 200
    assert [item["id"] for item in alice_events.json()] == [event_id]
    event = alice_events.json()[0]
    assert event["overlay_id"] == overlay["id"]
    assert event["event_key"] == "rose"
    assert event["platform"] == "tiktok_live"
    assert event["status"] == "queued"

    count = await client.get(
        f"{API_PREFIX}/users/me/live-events/count", cookies=alice_cookies
    )
    assert count.json() == 1
    filtered = await client.get(
        f"{API_PREFIX}/users/me/live-events",
        cookies=alice_cookies,
        params={"overlay_id": overlay["id"], "event_type": "gift"},
    )
    assert filtered.status_code == 200
    assert [item["id"] for item in filtered.json()] == [event_id]
    empty_filter = await client.get(
        f"{API_PREFIX}/users/me/live-events",
        cookies=alice_cookies,
        params={"status": "ignored"},
    )
    assert empty_filter.json() == []
    single = await client.get(
        f"{API_PREFIX}/users/me/live-events/{event_id}",
        cookies=alice_cookies,
    )
    assert single.status_code == 200
    assert single.json()["id"] == event_id

    tested = await client.post(
        f"{API_PREFIX}/users/me/overlays/{overlay['id']}/test-event",
        cookies=alice_cookies,
        json={"type": "follow", "event_key": "follow"},
    )
    assert tested.status_code == 202
    assert tested.json()["status"] == "ignored"
    assert tested.json()["actions_created"] == 0

    assert (
        await client.get(f"{API_PREFIX}/users/me/live-events", cookies=bob_cookies)
    ).json() == []
    assert (
        await client.get(
            f"{API_PREFIX}/users/me/live-events/{event_id}",
            cookies=bob_cookies,
        )
    ).status_code == 404
    assert (await client.get(f"{API_PREFIX}/users/me/live-events")).status_code == 401

    disabled = await client.patch(
        f"{API_PREFIX}/users/me/overlays/{overlay['id']}",
        cookies=alice_cookies,
        json={"is_active": False},
    )
    assert disabled.status_code == 200
    inactive_ingest = await client.post(
        f"{API_PREFIX}/live/ingest",
        headers={"X-Ingest-Token": token},
        json={"type": "follow", "event_key": "follow"},
    )
    assert inactive_ingest.status_code == 403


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
    channel, overlay, _ = await create_live_setup(alice_cookies, character["id"])

    public = await client.get(f"{API_PREFIX}/public/overlays/{overlay['token']}")
    assert public.status_code == 200
    payload = public.json()
    assert payload["id"] == overlay["id"]
    assert payload["character_id"] == character["id"]
    assert payload["channel_id"] == channel["id"]
    assert payload["character"]["id"] == character["id"]
    assert [item["id"] for item in payload["animations"]] == [animation["id"]]
    assert "user_id" not in payload
    assert "ingest_token" not in payload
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
        await client.get(f"{API_PREFIX}/public/overlays/{overlay['token']}")
    ).status_code == 404
