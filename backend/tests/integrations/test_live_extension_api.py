import httpx

from adapters.api.main import API_PREFIX


async def test_live_extension_pairing_ingest_and_revoke(
    client: httpx.AsyncClient,
    login_user,
    create_character,
    create_live_setup,
) -> None:
    alice_cookies, _ = await login_user(7601, "Alice")
    bob_cookies, _ = await login_user(7602, "Bob")
    alice_character = await create_character(alice_cookies, name="Alice Hero")
    _channel, overlay, _trigger = await create_live_setup(
        alice_cookies, alice_character["id"]
    )
    bob_character = await create_character(bob_cookies, name="Bob Hero")
    _bob_channel, bob_overlay, _bob_trigger = await create_live_setup(
        bob_cookies, bob_character["id"]
    )

    catalog = await client.get(f"{API_PREFIX}/live/extension/catalog")
    assert catalog.status_code == 200
    catalog_items = catalog.json()
    keys = {(item["event_type"], item["event_key"]) for item in catalog_items}
    assert ("gift", "rose") in keys
    assert ("follow", "follow") in keys
    rose = next(
        item
        for item in catalog_items
        if item["event_type"] == "gift" and item["event_key"] == "rose"
    )
    assert rose["coin_value"] == 1
    assert "роза" in rose["aliases"]

    anonymous = await client.post(
        f"{API_PREFIX}/users/me/live-extensions/pairing-codes",
        json={"overlay_id": overlay["id"]},
    )
    assert anonymous.status_code == 401

    foreign = await client.post(
        f"{API_PREFIX}/users/me/live-extensions/pairing-codes",
        cookies=bob_cookies,
        json={"overlay_id": overlay["id"]},
    )
    assert foreign.status_code == 404

    created = await client.post(
        f"{API_PREFIX}/users/me/live-extensions/pairing-codes",
        cookies=alice_cookies,
        json={"overlay_id": overlay["id"]},
    )
    assert created.status_code == 201, created.text
    pairing = created.json()
    assert len(pairing["code"]) == 9
    assert pairing["code"][4] == "-"
    assert pairing["expires_at"]

    bad_code = await client.post(
        f"{API_PREFIX}/live/extension/pair",
        json={"code": "AAAA-AAAA", "device_name": "Chrome"},
    )
    assert bad_code.status_code == 401

    raw_code = pairing["code"].replace("-", "").lower()
    paired = await client.post(
        f"{API_PREFIX}/live/extension/pair",
        json={"code": raw_code, "device_name": " Chrome "},
    )
    assert paired.status_code == 200, paired.text
    pair_payload = paired.json()
    token = pair_payload["token"]
    assert token
    connection = pair_payload["connection"]
    assert connection["overlay_id"] == overlay["id"]
    assert connection["name"] == "Chrome"
    assert connection["is_active"] is True
    assert connection["revoked_at"] is None
    assert len(pair_payload["catalog"]) == len(catalog_items)

    reused = await client.post(
        f"{API_PREFIX}/live/extension/pair",
        json={"code": pairing["code"]},
    )
    assert reused.status_code == 401

    other_code = await client.post(
        f"{API_PREFIX}/users/me/live-extensions/pairing-codes",
        cookies=alice_cookies,
        json={"overlay_id": bob_overlay["id"]},
    )
    assert other_code.status_code == 404

    ingested = await client.post(
        f"{API_PREFIX}/live/ingest",
        headers={"X-Ingest-Token": token},
        json={
            "event_id": "extension-gift-1",
            "type": "gift",
            "event_key": "rose",
            "actor_username": "viewer",
        },
    )
    assert ingested.status_code == 202, ingested.text
    assert ingested.json()["actions_created"] == 1
    assert ingested.json()["status"] == "queued"
    duplicate = await client.post(
        f"{API_PREFIX}/live/ingest",
        headers={"X-Ingest-Token": token},
        json={
            "event_id": "extension-gift-1",
            "type": "gift",
            "event_key": "rose",
        },
    )
    assert duplicate.status_code == 202
    assert duplicate.json()["duplicate"] is True

    listed = await client.get(
        f"{API_PREFIX}/users/me/live-extensions",
        cookies=alice_cookies,
    )
    assert listed.status_code == 200
    connections = listed.json()
    assert [item["id"] for item in connections] == [connection["id"]]
    assert connections[0]["last_used_at"] is not None
    bob_listed = await client.get(
        f"{API_PREFIX}/users/me/live-extensions",
        cookies=bob_cookies,
    )
    assert bob_listed.json() == []

    foreign_revoke = await client.delete(
        f"{API_PREFIX}/users/me/live-extensions/{connection['id']}",
        cookies=bob_cookies,
    )
    assert foreign_revoke.status_code == 404

    revoked = await client.delete(
        f"{API_PREFIX}/users/me/live-extensions/{connection['id']}",
        cookies=alice_cookies,
    )
    assert revoked.status_code == 204
    assert (
        await client.get(
            f"{API_PREFIX}/users/me/live-extensions",
            cookies=alice_cookies,
        )
    ).json() == []

    after_revoke = await client.post(
        f"{API_PREFIX}/live/ingest",
        headers={"X-Ingest-Token": token},
        json={"type": "follow", "event_key": "follow", "event_id": "after-revoke"},
    )
    assert after_revoke.status_code == 401


async def test_live_extension_pair_validation_edge_cases(
    client: httpx.AsyncClient,
    login_user,
    create_character,
    create_live_setup,
    extension_pairing_store,
) -> None:
    cookies, _ = await login_user(7603, "Carol")
    character = await create_character(cookies, name="Carol Hero")
    _channel, overlay, _ = await create_live_setup(cookies, character["id"])

    malformed = await client.post(
        f"{API_PREFIX}/live/extension/pair",
        json={"code": "x" * 33},
    )
    assert malformed.status_code == 422
    blank = await client.post(
        f"{API_PREFIX}/live/extension/pair",
        json={"code": "---"},
    )
    assert blank.status_code == 401

    extension_pairing_store.fail = True
    unavailable = await client.post(
        f"{API_PREFIX}/users/me/live-extensions/pairing-codes",
        cookies=cookies,
        json={"overlay_id": overlay["id"]},
    )
    assert unavailable.status_code == 503
