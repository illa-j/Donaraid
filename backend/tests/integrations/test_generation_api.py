from datetime import UTC, datetime, timedelta
from unittest.mock import AsyncMock
from uuid import UUID

import httpx
from fastapi import FastAPI

from adapters.api.dependencies import get_generation_pipeline_service
from adapters.api.dependencies.storage import get_object_storage
from adapters.api.main import API_PREFIX
from adapters.database import DatabaseManager
from adapters.database.repositories import GenerationRepository
from adapters.settings import settings
from domain.enums import GenerationStatus
from domain.exceptions import StorageError, ValidationError
from ports.services import ObjectStorageInterface, PresignedUpload


class FakeObjectStorage(ObjectStorageInterface):
    def __init__(self) -> None:
        self.error: Exception | None = None
        self.upload_key: str | None = None

    async def presign_upload(
        self, *, key: str, content_type: str, size_bytes: int
    ) -> PresignedUpload:
        self.upload_key = key
        if self.error is not None:
            raise self.error
        return PresignedUpload(
            upload_url=f"https://storage.test/upload/{key}",
            method="PUT",
            headers={"Content-Type": content_type},
            key=key,
            public_url=f"https://cdn.test/{key}",
            expires_at=datetime.now(UTC) + timedelta(minutes=5),
        )

    async def presign_download(self, key: str) -> str:
        return f"https://storage.test/download/{key}"

    async def delete_prefix(self, prefix: str) -> int:
        return 0

    def public_url(self, key: str) -> str:
        return f"https://cdn.test/{key}"


async def test_generation_options_endpoint(
    client: httpx.AsyncClient, app: FastAPI
) -> None:
    response = await client.get(f"{API_PREFIX}/generations/options")
    assert response.status_code == 200, response.text
    body = response.json()
    assert body["character_providers"] == [
        {
            "id": "hunyuan",
            "label": "Hunyuan 2.1",
            "description": "Local studio model — balanced quality and cost.",
            "cost_credits": 40,
        },
    ]
    assert body["animation_cost_credits"] == 25
    assert body["animation_duration_seconds"] == {
        "min": 2,
        "max": 10,
        "default": 3,
    }
    assert body["max_prompt_length"] == 1024
    assert body["max_clip_name_length"] == 40

    openapi = app.openapi()
    assert openapi["components"]["schemas"]["GenerationProvider"]["enum"] == [
        "hunyuan",
        "hymotion",
    ]
    assert (
        f"{API_PREFIX}/users/me/generations/{{generation_id}}/cancel"
        not in openapi["paths"]
    )


async def test_upload_presign_and_validation(
    app: FastAPI, client: httpx.AsyncClient, login_user
) -> None:
    cookies, user_id = await login_user(8901, "Uploader")
    storage = FakeObjectStorage()
    app.dependency_overrides[get_object_storage] = lambda: storage
    try:
        response = await client.post(
            f"{API_PREFIX}/uploads/presign",
            cookies=cookies,
            json={"content_type": "image/png", "size_bytes": 1234},
        )
        assert response.status_code == 201, response.text
        body = response.json()
        assert body["method"] == "PUT"
        assert body["headers"] == {"Content-Type": "image/png"}
        assert body["upload_url"].startswith("https://storage.test/upload/")
        assert body["public_url"].startswith("https://cdn.test/users/")
        assert storage.upload_key is not None
        assert storage.upload_key.startswith(f"users/{user_id}/uploads/")
        assert storage.upload_key.endswith(".png")
        assert body["key"] == storage.upload_key

        storage.error = StorageError("Object storage unavailable")
        invalid = await client.post(
            f"{API_PREFIX}/uploads/presign",
            cookies=cookies,
            json={"content_type": "image/webp", "size_bytes": 10},
        )
        assert invalid.status_code == 502
        storage.error = ValidationError("content_type", "Bad content type")
        bad = await client.post(
            f"{API_PREFIX}/uploads/presign",
            cookies=cookies,
            json={"content_type": "image/jpeg", "size_bytes": 10},
        )
        assert bad.status_code == 422

        for payload in (
            {"content_type": "image/gif", "size_bytes": 10},
            {"content_type": "image/png", "size_bytes": 0},
            {"content_type": "image/png", "size_bytes": 10 * 1024 * 1024 + 1},
        ):
            bad = await client.post(
                f"{API_PREFIX}/uploads/presign",
                cookies=cookies,
                json=payload,
            )
            assert bad.status_code == 422

        anonymous = await client.post(
            f"{API_PREFIX}/uploads/presign",
            json={"content_type": "image/png", "size_bytes": 10},
        )
        assert anonymous.status_code == 401
    finally:
        app.dependency_overrides.pop(get_object_storage, None)


async def test_generation_create_list_and_retry(
    client: httpx.AsyncClient,
    login_user,
    fund_user,
    create_character,
    db: DatabaseManager,
) -> None:
    cookies, user_id = await login_user(8902, "Creator")
    await fund_user(user_id, 200)
    payload = {
        "type": "character",
        "provider": "hunyuan",
        "prompt": "A mint moon robot",
        "input_image_url": "https://cdn.test/users/u/ref.png",
    }
    created = await client.post(
        f"{API_PREFIX}/users/me/generations", cookies=cookies, json=payload
    )
    assert created.status_code == 201, created.text
    generation = created.json()
    assert generation["provider"] == "hunyuan"
    assert generation["credits_spent"] == 40
    assert generation["status"] == "pending"
    assert generation["progress"] == 0
    assert generation["duration_seconds"] is None
    assert generation["result"] is None
    assert generation["clip_name"] is None
    assert generation["is_loop"] is None
    assert generation["stage"] is None

    listed = await client.get(f"{API_PREFIX}/users/me/generations", cookies=cookies)
    assert listed.status_code == 200
    assert listed.json()[0]["id"] == generation["id"]
    count = await client.get(
        f"{API_PREFIX}/users/me/generations/count", cookies=cookies
    )
    assert count.json() == 1
    detail = await client.get(
        f"{API_PREFIX}/users/me/generations/{generation['id']}", cookies=cookies
    )
    assert detail.status_code == 200

    cancelled = await client.post(
        f"{API_PREFIX}/users/me/generations/{generation['id']}/cancel",
        cookies=cookies,
    )
    assert cancelled.status_code == 404
    wallet = await client.get(f"{API_PREFIX}/users/me/wallet", cookies=cookies)
    assert wallet.json()["balance"] == 160

    failed = await GenerationRepository(db).finish(
        UUID(generation["id"]), GenerationStatus.FAILED, error="failed"
    )
    assert failed is True
    await db.commit()
    retried = await client.post(
        f"{API_PREFIX}/users/me/generations/{generation['id']}/retry",
        cookies=cookies,
    )
    assert retried.status_code == 201, retried.text
    assert retried.json()["status"] == "pending"
    assert retried.json()["id"] != generation["id"]
    assert retried.json()["provider"] == "hunyuan"
    wallet = await client.get(f"{API_PREFIX}/users/me/wallet", cookies=cookies)
    assert wallet.json()["balance"] == 120

    active_retry = await client.post(
        f"{API_PREFIX}/users/me/generations/{retried.json()['id']}/retry",
        cookies=cookies,
    )
    assert active_retry.status_code == 409

    poor_cookies, _ = await login_user(8904, "Poor")
    insufficient = await client.post(
        f"{API_PREFIX}/users/me/generations",
        cookies=poor_cookies,
        json=payload,
    )
    assert insufficient.status_code == 400
    assert "Not enough credits" in insufficient.json()["detail"]

    for invalid in (
        {"type": "character", "provider": "hunyuan", "prompt": "x"},
        {
            "type": "character",
            "provider": "hunyuan",
            "prompt": "x",
            "input_image_url": "ftp://bad",
        },
        {
            "type": "character",
            "provider": "other",
            "prompt": "x",
            "input_image_url": "https://cdn.test/ref.png",
        },
        {
            "type": "character",
            "provider": "hy3d36",
            "prompt": "x",
            "input_image_url": "https://cdn.test/ref.png",
        },
        {
            "type": "character",
            "provider": "hunyuan",
            "prompt": "x",
            "input_image_url": "https://cdn.test/ref.png",
            "clip_name": "wave",
        },
    ):
        response = await client.post(
            f"{API_PREFIX}/users/me/generations", cookies=cookies, json=invalid
        )
        assert response.status_code == 422, (invalid, response.text)

    unrigged = await create_character(cookies, name="Flat")
    animation_payload = {
        "type": "animation",
        "character_id": unrigged["id"],
        "prompt": "Wave hello",
        "duration_seconds": 3,
        "clip_name": "wave_hello",
        "is_loop": False,
    }
    unrigged_response = await client.post(
        f"{API_PREFIX}/users/me/generations",
        cookies=cookies,
        json=animation_payload,
    )
    assert unrigged_response.status_code == 422
    assert "rigged" in unrigged_response.json()["detail"]

    rigged = await create_character(cookies, name="Rigged", is_rigged=True)
    await fund_user(user_id, 25)
    animation_payload["character_id"] = rigged["id"]
    animation = await client.post(
        f"{API_PREFIX}/users/me/generations",
        cookies=cookies,
        json=animation_payload,
    )
    assert animation.status_code == 201, animation.text
    body = animation.json()
    assert body["provider"] == "hymotion"
    assert body["clip_name"] == "wave_hello"
    assert body["is_loop"] is False
    assert body["duration_seconds"] == 3
    assert body["credits_spent"] == 25

    for field, value in (
        ("duration_seconds", 1),
        ("duration_seconds", 11),
        ("clip_name", "Bad Name"),
        ("prompt", ""),
    ):
        bad_animation = await client.post(
            f"{API_PREFIX}/users/me/generations",
            cookies=cookies,
            json={**animation_payload, field: value},
        )
        assert bad_animation.status_code == 422
    bad_provider = await client.post(
        f"{API_PREFIX}/users/me/generations",
        cookies=cookies,
        json={**animation_payload, "provider": "hunyuan"},
    )
    assert bad_provider.status_code == 422

    # Foreign generation IDs are not visible for reads or retry.
    other_cookies, _ = await login_user(8903, "Other")
    assert (
        await client.get(
            f"{API_PREFIX}/users/me/generations/{generation['id']}",
            cookies=other_cookies,
        )
    ).status_code == 404
    assert (
        await client.post(
            f"{API_PREFIX}/users/me/generations/{generation['id']}/retry",
            cookies=other_cookies,
        )
    ).status_code == 404


async def test_runpod_webhook_validation_and_dispatch(
    app: FastAPI,
    client: httpx.AsyncClient,
    monkeypatch,
) -> None:
    service = AsyncMock()
    service.sync_job.return_value = object()
    app.dependency_overrides[get_generation_pipeline_service] = lambda: service
    monkeypatch.setattr(settings.GENERATION_SETTINGS, "RUNPOD_WEBHOOK_SECRET", "secret")
    try:
        unauthorized = await client.post(
            f"{API_PREFIX}/webhooks/runpod",
            json={"id": "job-1"},
        )
        assert unauthorized.status_code == 401
        bad_payload = await client.post(
            f"{API_PREFIX}/webhooks/runpod",
            headers={"X-RunPod-Secret": "secret"},
            content=b"not-json",
        )
        assert bad_payload.status_code == 422
        missing = await client.post(
            f"{API_PREFIX}/webhooks/runpod",
            headers={"X-RunPod-Secret": "secret"},
            json={"status": "COMPLETED"},
        )
        assert missing.status_code == 422

        processed = await client.post(
            f"{API_PREFIX}/webhooks/runpod",
            headers={"X-RunPod-Secret": "secret"},
            json={"id": "job-1"},
        )
        assert processed.status_code == 202
        assert processed.json() == {"status": "processed"}
        service.sync_job.assert_awaited_with("job-1")

        service.sync_job.return_value = None
        ignored = await client.post(
            f"{API_PREFIX}/webhooks/runpod",
            headers={"X-RunPod-Secret": "secret"},
            json={"job_id": "unknown"},
        )
        assert ignored.status_code == 202
        assert ignored.json() == {"status": "ignored"}

        list_payload = await client.post(
            f"{API_PREFIX}/webhooks/runpod",
            headers={"X-RunPod-Secret": "secret"},
            json=["not", "dict"],
        )
        assert list_payload.status_code == 422
    finally:
        app.dependency_overrides.pop(get_generation_pipeline_service, None)
        monkeypatch.setattr(settings.GENERATION_SETTINGS, "RUNPOD_WEBHOOK_SECRET", "")
