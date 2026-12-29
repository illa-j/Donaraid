from uuid import UUID

import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.api.main import API_PREFIX
from adapters.database.repositories import CollectionRepository


async def test_public_visibility_for_characters_animations_and_collections(
    client: httpx.AsyncClient,
    db_session: AsyncSession,
    login_user,
    create_character,
    create_animation,
) -> None:
    alice_headers, _ = await login_user(1101, "Alice")
    private_character = await create_character(
        alice_headers, name="Private", is_public=False
    )
    public_character = await create_character(
        alice_headers, name="Public", is_public=True
    )
    private_animation = await create_animation(
        alice_headers,
        private_character["id"],
        name="Private wave",
    )
    public_animation = await create_animation(
        alice_headers,
        public_character["id"],
        name="Public wave",
    )

    public_collection_response = await client.post(
        f"{API_PREFIX}/users/me/collections",
        headers=alice_headers,
        json={"name": "Public set", "is_public": True},
    )
    assert public_collection_response.status_code == 201
    public_collection = public_collection_response.json()
    private_collection_response = await client.post(
        f"{API_PREFIX}/users/me/collections",
        headers=alice_headers,
        json={"name": "Private set", "is_public": False},
    )
    assert private_collection_response.status_code == 201
    private_collection = private_collection_response.json()

    collections = CollectionRepository(db_session)
    assert await collections.add_character(
        UUID(public_collection["id"]), UUID(public_character["id"])
    )
    assert await collections.add_character(
        UUID(public_collection["id"]), UUID(private_character["id"])
    )
    await db_session.commit()

    characters = await client.get(f"{API_PREFIX}/public/characters")
    assert characters.status_code == 200
    assert {item["id"] for item in characters.json()} == {
        public_character["id"]
    }
    assert (
        await client.get(
            f"{API_PREFIX}/public/characters/{private_character['id']}"
        )
    ).status_code == 404
    public_character_response = await client.get(
        f"{API_PREFIX}/public/characters/{public_character['id']}"
    )
    assert public_character_response.status_code == 200

    public_animations = await client.get(
        f"{API_PREFIX}/public/characters/{public_character['id']}/animations"
    )
    assert public_animations.status_code == 200
    assert [item["id"] for item in public_animations.json()] == [
        public_animation["id"]
    ]
    assert (
        await client.get(
            f"{API_PREFIX}/public/characters/{private_character['id']}/animations"
        )
    ).status_code == 404
    assert (
        await client.get(
            f"{API_PREFIX}/public/animations/{public_animation['id']}"
        )
    ).status_code == 200
    assert (
        await client.get(
            f"{API_PREFIX}/public/animations/{private_animation['id']}"
        )
    ).status_code == 404

    collections_response = await client.get(
        f"{API_PREFIX}/public/collections"
    )
    assert collections_response.status_code == 200
    assert [item["id"] for item in collections_response.json()] == [
        public_collection["id"]
    ]
    assert (
        await client.get(
            f"{API_PREFIX}/public/collections/{private_collection['id']}"
        )
    ).status_code == 404
    detail = await client.get(
        f"{API_PREFIX}/public/collections/{public_collection['id']}"
    )
    assert detail.status_code == 200
    assert [item["id"] for item in detail.json()["characters"]] == [
        public_character["id"]
    ]

    hidden = await client.patch(
        f"{API_PREFIX}/users/me/characters/{public_character['id']}",
        headers=alice_headers,
        json={"is_public": False},
    )
    assert hidden.status_code == 200
    assert (
        await client.get(
            f"{API_PREFIX}/public/characters/{public_character['id']}"
        )
    ).status_code == 404
    assert (
        await client.get(
            f"{API_PREFIX}/public/animations/{public_animation['id']}"
        )
    ).status_code == 404
