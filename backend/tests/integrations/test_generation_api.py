import io
import json
from uuid import UUID

import httpx
from fastapi import FastAPI
from PIL import Image

from adapters.api.dependencies import (
    get_generation_pipeline_service,
    get_generation_result_signer,
)
from adapters.api.main import API_PREFIX
from adapters.database import DatabaseManager
from adapters.database.repositories import CharacterRepository, GenerationRepository
from adapters.settings import settings
from domain.enums import GenerationStatus
from tests.integrations.conftest import FakeObjectStorage


def image_bytes(fmt: str = "PNG", size: tuple[int, int] = (128, 128)) -> bytes:
    output = io.BytesIO()
    Image.new("RGB", size, color=(20, 100, 200)).save(output, format=fmt)
    return output.getvalue()


def character_form(**overrides: str) -> dict[str, str]:
    data = {
        "provider": "hunyuan",
        "prompt": "A mint moon robot",
    }
    data.update(overrides)
    return data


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
    assert f"{API_PREFIX}/uploads/presign" not in openapi["paths"]
    character_path = openapi["paths"][f"{API_PREFIX}/users/me/generations/character"][
        "post"
    ]
    assert "multipart/form-data" in character_path["requestBody"]["content"]


async def test_character_multipart_generation_and_idempotency(
    app: FastAPI,
    client: httpx.AsyncClient,
    login_user,
    fund_user,
    generation_input_buffer,
    generation_dispatch_queue,
    monkeypatch,
) -> None:
    del app
    cookies, user_id = await login_user(8902, "Creator")
    await fund_user(user_id, 200)
    photo = image_bytes("PNG")
    response = await client.post(
        f"{API_PREFIX}/users/me/generations/character",
        cookies=cookies,
        data=character_form(),
        files={"image": ("photo.png", photo, "image/png")},
        headers={"Idempotency-Key": "char-idem-1"},
    )
    assert response.status_code == 201, response.text
    generation = response.json()
    assert generation["provider"] == "hunyuan"
    assert generation["credits_spent"] == 40
    assert generation["status"] == "pending"
    assert generation["progress"] == 0
    assert generation["input_image_url"] is None
    assert generation["duration_seconds"] is None
    assert generation["result"] is None
    assert generation["clip_name"] is None
    assert generation["is_loop"] is None
    assert generation["stage"] is None
    assert generation["seed"] is not None
    assert UUID(generation["id"]) in generation_input_buffer.items
    stored_input = generation_input_buffer.items[UUID(generation["id"])]
    assert stored_input.image_mime == "image/jpeg"
    assert stored_input.size_bytes > 0
    assert generation_input_buffer.ttls[UUID(generation["id"])] == (
        settings.GENERATION_SETTINGS.GENERATION_INPUT_TTL_SECONDS
    )
    assert generation_dispatch_queue.ids == [UUID(generation["id"])]

    repeated = await client.post(
        f"{API_PREFIX}/users/me/generations/character",
        cookies=cookies,
        data=character_form(),
        files={"image": ("photo.png", photo, "image/png")},
        headers={"Idempotency-Key": "char-idem-1"},
    )
    assert repeated.status_code == 201, repeated.text
    assert repeated.json()["id"] == generation["id"]
    wallet = await client.get(f"{API_PREFIX}/users/me/wallet", cookies=cookies)
    assert wallet.json()["balance"] == 160
    assert len(generation_dispatch_queue.ids) == 2

    for data, files in (
        (
            character_form(provider="hy3d36"),
            {"image": ("photo.png", photo, "image/png")},
        ),
        (
            character_form(provider="hymotion"),
            {"image": ("photo.png", photo, "image/png")},
        ),
        (character_form(prompt="   "), {"image": ("photo.png", photo, "image/png")}),
        (character_form(), {"image": ("photo.png", b"not-image", "image/png")}),
        (character_form(), None),
    ):
        bad = await client.post(
            f"{API_PREFIX}/users/me/generations/character",
            cookies=cookies,
            data=data,
            files=files,
        )
        assert bad.status_code == 422, (data, bad.text)

    anonymous = await client.post(
        f"{API_PREFIX}/users/me/generations/character",
        data=character_form(),
        files={"image": ("photo.png", photo, "image/png")},
    )
    assert anonymous.status_code == 401

    old_json = await client.post(
        f"{API_PREFIX}/users/me/generations",
        cookies=cookies,
        json={
            "type": "character",
            "provider": "hunyuan",
            "prompt": "Hero",
            "input_image_url": "https://cdn.test/users/u/ref.png",
        },
    )
    assert old_json.status_code == 422

    monkeypatch.setattr(settings.GENERATION_SETTINGS, "GENERATION_IMAGE_MAX_BYTES", 10)
    too_large = await client.post(
        f"{API_PREFIX}/users/me/generations/character",
        cookies=cookies,
        data=character_form(),
        files={"image": ("photo.png", photo, "image/png")},
    )
    assert too_large.status_code == 422
    monkeypatch.setattr(
        settings.GENERATION_SETTINGS,
        "GENERATION_IMAGE_MAX_BYTES",
        10 * 1024 * 1024,
    )

    poor_cookies, _ = await login_user(8904, "Poor")
    insufficient = await client.post(
        f"{API_PREFIX}/users/me/generations/character",
        cookies=poor_cookies,
        data=character_form(),
        files={"image": ("photo.png", photo, "image/png")},
    )
    assert insufficient.status_code == 400
    assert "Not enough credits" in insufficient.json()["detail"]

    # A queue outage does not lose the generation; cron dispatch picks it up.
    generation_dispatch_queue.fail = True
    queued_failure = await client.post(
        f"{API_PREFIX}/users/me/generations/character",
        cookies=cookies,
        data=character_form(),
        files={"image": ("photo.png", photo, "image/png")},
    )
    assert queued_failure.status_code == 201
    generation_dispatch_queue.fail = False


async def test_generation_create_list_and_retry(
    client: httpx.AsyncClient,
    login_user,
    fund_user,
    create_character,
    db: DatabaseManager,
) -> None:
    cookies, user_id = await login_user(8903, "Creator")
    await fund_user(user_id, 200)
    rigged = await create_character(cookies, name="Rigged", is_rigged=True)
    animation_payload = {
        "type": "animation",
        "character_id": rigged["id"],
        "prompt": "Wave hello",
        "duration_seconds": 3,
        "clip_name": "wave_hello",
        "is_loop": False,
    }
    created = await client.post(
        f"{API_PREFIX}/users/me/generations",
        cookies=cookies,
        json=animation_payload,
    )
    assert created.status_code == 201, created.text
    generation = created.json()
    assert generation["provider"] == "hymotion"
    assert generation["clip_name"] == "wave_hello"
    assert generation["is_loop"] is False
    assert generation["duration_seconds"] == 3
    assert generation["credits_spent"] == 25
    assert generation["status"] == "pending"
    assert generation["progress"] == 0
    assert generation["result"] is None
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
    assert wallet.json()["balance"] == 175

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
    assert retried.json()["provider"] == "hymotion"
    wallet = await client.get(f"{API_PREFIX}/users/me/wallet", cookies=cookies)
    assert wallet.json()["balance"] == 150

    active_retry = await client.post(
        f"{API_PREFIX}/users/me/generations/{retried.json()['id']}/retry",
        cookies=cookies,
    )
    assert active_retry.status_code == 409

    for invalid in (
        {"type": "animation", "prompt": "x"},
        {**animation_payload, "duration_seconds": 1},
        {**animation_payload, "duration_seconds": 11},
        {**animation_payload, "clip_name": "Bad Name"},
        {**animation_payload, "prompt": ""},
        {**animation_payload, "provider": "hunyuan"},
        {**animation_payload, "type": "character"},
    ):
        response = await client.post(
            f"{API_PREFIX}/users/me/generations", cookies=cookies, json=invalid
        )
        assert response.status_code == 422, (invalid, response.text)

    unrigged = await create_character(cookies, name="Flat")
    unrigged_response = await client.post(
        f"{API_PREFIX}/users/me/generations",
        cookies=cookies,
        json={**animation_payload, "character_id": unrigged["id"]},
    )
    assert unrigged_response.status_code == 422
    assert "rigged" in unrigged_response.json()["detail"]

    # Foreign generation IDs are not visible for reads or retry.
    other_cookies, _ = await login_user(8905, "Other")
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


async def test_character_retry_requires_new_photo(
    client: httpx.AsyncClient,
    login_user,
    fund_user,
    db: DatabaseManager,
) -> None:
    cookies, user_id = await login_user(8906, "Retry")
    await fund_user(user_id, 100)
    created = await client.post(
        f"{API_PREFIX}/users/me/generations/character",
        cookies=cookies,
        data=character_form(),
        files={"image": ("photo.png", image_bytes(), "image/png")},
    )
    assert created.status_code == 201
    assert (
        await GenerationRepository(db).finish(
            UUID(created.json()["id"]), GenerationStatus.FAILED, error="failed"
        )
        is True
    )
    await db.commit()
    retried = await client.post(
        f"{API_PREFIX}/users/me/generations/{created.json()['id']}/retry",
        cookies=cookies,
    )
    assert retried.status_code == 422
    assert "new photo" in retried.json()["detail"].lower()


async def test_internal_result_upload_endpoint(
    client: httpx.AsyncClient,
    login_user,
    fund_user,
    db: DatabaseManager,
    fake_object_storage: FakeObjectStorage,
) -> None:
    cookies, user_id = await login_user(8907, "Uploader")
    await fund_user(user_id, 100)
    created = await client.post(
        f"{API_PREFIX}/users/me/generations/character",
        cookies=cookies,
        data=character_form(),
        files={"image": ("photo.png", image_bytes(), "image/png")},
    )
    assert created.status_code == 201
    generation_id = UUID(created.json()["id"])
    signer = get_generation_result_signer()
    token = signer.create_token(generation_id)
    glb = b"glTF" + b"\x00" * 16
    png = image_bytes()
    meta = {
        "rig": {"ok": True, "seed": 7, "error": None},
        "clips": ["idle"],
        "duration_ms": 1000,
        "metadata": {"duration_ms": 1000},
    }

    unauthorized = await client.post(
        f"{API_PREFIX}/internal/generations/{generation_id}/result",
        data={"result": "{}"},
        files={"model_glb": ("model.glb", glb, "model/gltf-binary")},
    )
    assert unauthorized.status_code == 401

    bad_token = await client.post(
        f"{API_PREFIX}/internal/generations/{generation_id}/result",
        headers={"X-Result-Token": "bad"},
        data={"result": "{}"},
        files={"model_glb": ("model.glb", glb, "model/gltf-binary")},
    )
    assert bad_token.status_code == 401

    bad_meta = await client.post(
        f"{API_PREFIX}/internal/generations/{generation_id}/result",
        headers={"X-Result-Token": token},
        data={"result": "not-json"},
        files={"model_glb": ("model.glb", glb, "model/gltf-binary")},
    )
    assert bad_meta.status_code == 422

    bad_artifact = await client.post(
        f"{API_PREFIX}/internal/generations/{generation_id}/result",
        headers={"X-Result-Token": token},
        data={"result": "{}"},
        files={"model_glb": ("model.glb", b"not-glb", "model/gltf-binary")},
    )
    assert bad_artifact.status_code == 422

    processed = await client.post(
        f"{API_PREFIX}/internal/generations/{generation_id}/result",
        headers={"Authorization": f"Bearer {token}"},
        data={"result": json.dumps(meta)},
        files={
            "model_glb": ("model.glb", glb, "model/gltf-binary"),
            "preview_png": ("preview.png", png, "image/png"),
        },
    )
    assert processed.status_code == 200, processed.text
    assert processed.json() == {
        "status": "processed",
        "generation_id": str(generation_id),
    }
    detail = await client.get(
        f"{API_PREFIX}/users/me/generations/{generation_id}", cookies=cookies
    )
    assert detail.status_code == 200
    assert detail.json()["status"] == "completed"
    character = await CharacterRepository(db).get_by_id(
        UUID(detail.json()["character_id"])
    )
    assert character is not None
    assert character.model_url == (
        f"https://cdn.test/generations/{generation_id}/model.glb"
    )
    assert character.preview_url == (
        f"https://cdn.test/generations/{generation_id}/preview.png"
    )
    assert f"generations/{generation_id}/model.glb" in fake_object_storage.objects

    repeated = await client.post(
        f"{API_PREFIX}/internal/generations/{generation_id}/result",
        headers={"X-Result-Token": token},
        data={"result": json.dumps(meta)},
        files={"model_glb": ("model.glb", glb, "model/gltf-binary")},
    )
    assert repeated.status_code == 200

    other_generation = await client.post(
        f"{API_PREFIX}/users/me/generations/character",
        cookies=cookies,
        data=character_form(),
        files={"image": ("photo.png", image_bytes(), "image/png")},
    )
    assert other_generation.status_code == 201


async def test_runpod_webhook_validation_and_dispatch(
    app: FastAPI,
    client: httpx.AsyncClient,
    monkeypatch,
) -> None:
    from unittest.mock import AsyncMock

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
