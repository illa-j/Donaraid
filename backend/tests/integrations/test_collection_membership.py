import httpx

from adapters.api.main import API_PREFIX


async def test_collection_membership_and_character_ids(
    client: httpx.AsyncClient,
    login_user,
    create_character,
) -> None:
    alice_cookies, _ = await login_user(5201, "Alice")
    bob_cookies, _ = await login_user(5202, "Bob")
    alice_one = await create_character(alice_cookies, name="Alice one")
    alice_two = await create_character(alice_cookies, name="Alice two")
    bob_public = await create_character(
        bob_cookies, name="Bob public", is_public=True
    )
    bob_private = await create_character(
        bob_cookies, name="Bob private", is_public=False
    )

    created = await client.post(
        f"{API_PREFIX}/users/me/collections",
        cookies=alice_cookies,
        json={"name": "Favorites"},
    )
    assert created.status_code == 201
    collection = created.json()
    assert collection["character_ids"] == []
    collection_id = collection["id"]

    added = await client.post(
        f"{API_PREFIX}/users/me/collections/{collection_id}/characters/"
        f"{alice_one['id']}",
        cookies=alice_cookies,
    )
    assert added.status_code == 200
    assert added.json()["character_ids"] == [alice_one["id"]]
    duplicate = await client.post(
        f"{API_PREFIX}/users/me/collections/{collection_id}/characters/"
        f"{alice_one['id']}",
        cookies=alice_cookies,
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["character_ids"] == [alice_one["id"]]

    fetched = await client.get(
        f"{API_PREFIX}/users/me/collections/{collection_id}",
        cookies=alice_cookies,
    )
    assert fetched.status_code == 200
    assert fetched.json()["character_ids"] == [alice_one["id"]]

    foreign_private = await client.post(
        f"{API_PREFIX}/users/me/collections/{collection_id}/characters/"
        f"{bob_private['id']}",
        cookies=alice_cookies,
    )
    assert foreign_private.status_code == 404
    foreign_public = await client.post(
        f"{API_PREFIX}/users/me/collections/{collection_id}/characters/"
        f"{bob_public['id']}",
        cookies=alice_cookies,
    )
    assert foreign_public.status_code == 200
    assert set(foreign_public.json()["character_ids"]) == {
        alice_one["id"],
        bob_public["id"],
    }

    patched = await client.patch(
        f"{API_PREFIX}/users/me/collections/{collection_id}",
        cookies=alice_cookies,
        json={"character_ids": [alice_one["id"], alice_two["id"]]},
    )
    assert patched.status_code == 200
    assert set(patched.json()["character_ids"]) == {
        alice_one["id"],
        alice_two["id"],
    }
    invalid_patch = await client.patch(
        f"{API_PREFIX}/users/me/collections/{collection_id}",
        cookies=alice_cookies,
        json={"character_ids": [bob_private["id"]]},
    )
    assert invalid_patch.status_code == 404
    null_patch = await client.patch(
        f"{API_PREFIX}/users/me/collections/{collection_id}",
        cookies=alice_cookies,
        json={"character_ids": None},
    )
    assert null_patch.status_code == 422

    foreign_add = await client.post(
        f"{API_PREFIX}/users/me/collections/{collection_id}/characters/"
        f"{alice_two['id']}",
        cookies=bob_cookies,
    )
    assert foreign_add.status_code == 404

    removed = await client.delete(
        f"{API_PREFIX}/users/me/collections/{collection_id}/characters/"
        f"{alice_one['id']}",
        cookies=alice_cookies,
    )
    assert removed.status_code == 200
    assert removed.json()["character_ids"] == [alice_two["id"]]

    public_collection = await client.post(
        f"{API_PREFIX}/users/me/collections",
        cookies=alice_cookies,
        json={"name": "Public", "is_public": True},
    )
    public_id = public_collection.json()["id"]
    await client.post(
        f"{API_PREFIX}/users/me/collections/{public_id}/characters/"
        f"{alice_one['id']}",
        cookies=alice_cookies,
    )
    await client.post(
        f"{API_PREFIX}/users/me/collections/{public_id}/characters/"
        f"{bob_public['id']}",
        cookies=alice_cookies,
    )
    public_detail = await client.get(
        f"{API_PREFIX}/public/collections/{public_id}"
    )
    assert public_detail.status_code == 200
    assert public_detail.json()["character_ids"] == [bob_public["id"]]
    assert [item["id"] for item in public_detail.json()["characters"]] == [
        bob_public["id"]
    ]


async def test_admin_membership_and_collection_error_edges(
    client: httpx.AsyncClient,
    admin_cookies: dict[str, str],
    login_user,
    create_character,
) -> None:
    from uuid import uuid7

    owner_cookies, owner_id = await login_user(5211, "Alice")
    other_cookies, _ = await login_user(5212, "Bob")
    character = await create_character(owner_cookies, name="Hero")

    collection = await client.post(
        f"{API_PREFIX}/collections",
        cookies=admin_cookies,
        json={"user_id": owner_id, "name": "Admin collection"},
    )
    assert collection.status_code == 201
    collection_id = collection.json()["id"]

    added = await client.post(
        f"{API_PREFIX}/collections/{collection_id}/characters/"
        f"{character['id']}",
        cookies=admin_cookies,
    )
    assert added.status_code == 200
    assert added.json()["character_ids"] == [character["id"]]
    removed = await client.delete(
        f"{API_PREFIX}/collections/{collection_id}/characters/"
        f"{character['id']}",
        cookies=admin_cookies,
    )
    assert removed.status_code == 200
    assert removed.json()["character_ids"] == []

    assert (
        await client.post(
            f"{API_PREFIX}/collections/{uuid7()}/characters/"
            f"{character['id']}",
            cookies=admin_cookies,
        )
    ).status_code == 404
    assert (
        await client.delete(
            f"{API_PREFIX}/collections/{uuid7()}/characters/"
            f"{character['id']}",
            cookies=admin_cookies,
        )
    ).status_code == 404
    assert (
        await client.delete(
            f"{API_PREFIX}/users/me/collections/{uuid7()}/characters/"
            f"{character['id']}",
            cookies=other_cookies,
        )
    ).status_code == 404
