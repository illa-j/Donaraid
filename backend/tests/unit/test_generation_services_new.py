import io
import json
import time
from uuid import uuid7

import pytest
from PIL import Image
from redis.exceptions import ConnectionError as RedisConnectionError

from adapters.images import PillowGenerationImageProcessor
from adapters.queue import ArqGenerationDispatchQueue
from adapters.redis import RedisGenerationInputBuffer
from adapters.security import ResultUploadTokenSigner
from domain.entities import GenerationImageInput
from domain.exceptions import ServiceUnavailableError, ValidationError


def make_image_bytes(
    *,
    width: int = 256,
    height: int = 256,
    mode: str = "RGB",
    image_format: str = "PNG",
) -> bytes:
    image = Image.new(
        mode, (width, height), color=(12, 120, 240, 128)[: 4 if mode == "RGBA" else 3]
    )
    output = io.BytesIO()
    image.save(output, format=image_format)
    return output.getvalue()


async def test_pillow_image_processor_normalizes_and_strips_metadata() -> None:
    processor = PillowGenerationImageProcessor(
        max_bytes=1024 * 1024,
        max_dimension=128,
        min_dimension=16,
        max_pixels=200_000,
    )
    source = make_image_bytes(width=512, height=256, mode="RGBA")
    normalized = await processor.normalize(source, content_type="text/plain")
    assert normalized.content_type == "image/jpeg"
    assert normalized.width == 128
    assert normalized.height == 64
    assert normalized.data.startswith(b"\xff\xd8\xff")
    assert normalized.sha256
    with Image.open(io.BytesIO(normalized.data)) as image:
        image.load()
        assert image.format == "JPEG"
        assert image.size == (128, 64)
        assert visible_rgb(image) > 0


def visible_rgb(image: Image.Image) -> int:
    pixel = image.convert("RGB").getpixel((0, 0))
    assert isinstance(pixel, tuple)
    return sum(pixel)


async def test_pillow_image_processor_rejects_bad_inputs() -> None:
    processor = PillowGenerationImageProcessor(
        max_bytes=1024 * 1024,
        max_dimension=2048,
        min_dimension=16,
        max_pixels=100_000,
    )
    with pytest.raises(ValidationError, match="non-empty"):
        await processor.normalize(b"")
    with pytest.raises(ValidationError, match="MB or smaller"):
        await processor.normalize(b"x" * (1024 * 1024 + 1))
    with pytest.raises(ValidationError, match="Could not read"):
        await processor.normalize(b"not-an-image")
    gif = io.BytesIO()
    Image.new("RGB", (32, 32)).save(gif, format="GIF")
    with pytest.raises(ValidationError, match="PNG, JPG or WebP"):
        await processor.normalize(gif.getvalue())
    tiny = make_image_bytes(width=8, height=8, image_format="PNG")
    with pytest.raises(ValidationError, match="at least 16x16"):
        await processor.normalize(tiny)
    huge = make_image_bytes(width=400, height=400, image_format="PNG")
    with pytest.raises(ValidationError, match="dimensions are too large"):
        await processor.normalize(huge)

    animated = io.BytesIO()
    frames = [Image.new("RGB", (32, 32), color=index * 20) for index in range(2)]
    frames[0].save(
        animated,
        format="PNG",
        save_all=True,
        append_images=frames[1:],
    )
    with pytest.raises(ValidationError, match="Animated images"):
        await processor.normalize(animated.getvalue())


class FakeRedis:
    def __init__(self) -> None:
        self.values: dict[str, str] = {}
        self.expirations: dict[str, int] = {}
        self.fail = False

    async def set(self, key: str, value: str, ex: int) -> None:
        if self.fail:
            raise RedisConnectionError("down")
        self.values[key] = value
        self.expirations[key] = ex

    async def get(self, key: str) -> str | None:
        if self.fail:
            raise RedisConnectionError("down")
        return self.values.get(key)

    async def delete(self, *keys: str) -> int:
        if self.fail:
            raise RedisConnectionError("down")
        removed = 0
        for key in keys:
            if key in self.values:
                removed += 1
                del self.values[key]
        return removed


async def test_redis_generation_input_buffer_round_trip_and_errors() -> None:
    redis = FakeRedis()
    buffer = RedisGenerationInputBuffer(redis)  # type: ignore[arg-type]
    generation_id = uuid7()
    payload = GenerationImageInput(
        image_base64="YWJj",
        image_mime="image/jpeg",
        image_sha256="abc",
        size_bytes=3,
    )
    await buffer.store(generation_id, payload, ttl_seconds=60)
    assert redis.expirations[f"donaraid:generation:input:{generation_id}"] == 60
    assert await buffer.load(generation_id) == payload
    assert await buffer.load(uuid7()) is None
    await buffer.delete(generation_id)
    assert await buffer.load(generation_id) is None

    with pytest.raises(ValidationError, match="TTL"):
        await buffer.store(generation_id, payload, ttl_seconds=0)
    with pytest.raises(ValidationError, match="empty"):
        await buffer.store(
            generation_id,
            GenerationImageInput("", "image/jpeg", "x", 1),
            ttl_seconds=1,
        )
    redis.fail = True
    with pytest.raises(ServiceUnavailableError):
        await buffer.store(generation_id, payload, ttl_seconds=5)
    with pytest.raises(ServiceUnavailableError):
        await buffer.load(generation_id)
    await buffer.delete(generation_id)
    redis.fail = False
    redis.values[f"donaraid:generation:input:{generation_id}"] = "not-json"
    assert await buffer.load(generation_id) is None
    redis.values[f"donaraid:generation:input:{generation_id}"] = json.dumps(
        {"image_base64": ""}
    )
    assert await buffer.load(generation_id) is None


def test_result_upload_token_signer_round_trip_and_tampering() -> None:
    signer = ResultUploadTokenSigner(secret="secret-key", ttl_seconds=60)
    generation_id = uuid7()
    token = signer.create_token(generation_id)
    assert signer.verify_token(token, generation_id) is True
    assert signer.verify_token(token, uuid7()) is False
    assert signer.verify_token("", generation_id) is False
    assert signer.verify_token("a.b.c", generation_id) is False
    assert signer.verify_token("missing-token", generation_id) is False
    encoded, signature = token.split(".", 1)
    assert signer.verify_token(f"{encoded}.x{signature[:1]}", generation_id) is False
    assert signer.verify_token(f"{encoded}!.{signature}", generation_id) is False
    assert signer.verify_token(f"e30.{signature}", generation_id) is False

    expired = ResultUploadTokenSigner(secret="secret-key", ttl_seconds=1)
    old_token = expired.create_token(generation_id)
    time.sleep(1.1)
    assert expired.verify_token(old_token, generation_id) is False

    with pytest.raises(ValueError, match="secret"):
        ResultUploadTokenSigner(secret="")
    with pytest.raises(ValueError, match="TTL"):
        ResultUploadTokenSigner(secret="key", ttl_seconds=0)


class FakeArqPool:
    def __init__(self) -> None:
        self.enqueued: list[tuple[str, tuple, dict]] = []
        self.closed = False

    async def enqueue_job(self, function: str, *args, **kwargs):
        self.enqueued.append((function, args, kwargs))

    async def aclose(self) -> None:
        self.closed = True


async def test_arq_queue_enqueues_deterministic_job_and_closes(monkeypatch) -> None:
    pool = FakeArqPool()

    async def fake_create_pool(*args, **kwargs):
        return pool

    import adapters.queue.arq_generation as module

    monkeypatch.setattr(module, "create_pool", fake_create_pool)
    queue = ArqGenerationDispatchQueue("redis://localhost:6379/0")
    generation_id = uuid7()
    await queue.enqueue(generation_id)
    assert pool.enqueued == [
        (
            "dispatch_generation_task",
            (str(generation_id),),
            {
                "_job_id": f"dispatch:{generation_id}",
                "_queue_name": "donaraid:arq",
            },
        )
    ]
    await queue.aclose()
    assert pool.closed is True
    await queue.aclose()


async def test_arq_queue_wraps_redis_errors(monkeypatch) -> None:
    import adapters.queue.arq_generation as module

    async def broken_pool(*args, **kwargs):
        raise RedisConnectionError("down")

    monkeypatch.setattr(module, "create_pool", broken_pool)
    queue = ArqGenerationDispatchQueue("redis://localhost:6379/0")
    with pytest.raises(ServiceUnavailableError):
        await queue.enqueue(uuid7())
