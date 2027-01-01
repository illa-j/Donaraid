import json
import logging
from uuid import UUID

from redis.asyncio import Redis
from redis.exceptions import RedisError

from domain.entities import GenerationImageInput
from domain.exceptions import ServiceUnavailableError, ValidationError
from ports.services import GenerationInputBufferInterface

logger = logging.getLogger(__name__)
_KEY_PREFIX = "donaraid:generation:input:"


def _key(generation_id: UUID) -> str:
    return f"{_KEY_PREFIX}{generation_id}"


class RedisGenerationInputBuffer(GenerationInputBufferInterface):
    def __init__(self, redis: Redis) -> None:
        self.redis = redis

    async def store(
        self,
        generation_id: UUID,
        payload: GenerationImageInput,
        *,
        ttl_seconds: int,
    ) -> None:
        if ttl_seconds <= 0:
            raise ValidationError("ttl", "Input buffer TTL must be positive")
        if not payload.image_base64 or not payload.image_mime:
            raise ValidationError("input_image", "Generation input is empty")
        serialized = json.dumps(
            {
                "image_base64": payload.image_base64,
                "image_mime": payload.image_mime,
                "image_sha256": payload.image_sha256,
                "size_bytes": payload.size_bytes,
            },
            separators=(",", ":"),
        )
        try:
            await self.redis.set(_key(generation_id), serialized, ex=ttl_seconds)
        except RedisError as exc:
            raise ServiceUnavailableError(
                "Generation input buffer is unavailable"
            ) from exc

    async def load(self, generation_id: UUID) -> GenerationImageInput | None:
        try:
            raw = await self.redis.get(_key(generation_id))
        except RedisError as exc:
            raise ServiceUnavailableError(
                "Generation input buffer is unavailable"
            ) from exc
        if raw is None:
            return None
        try:
            payload = json.loads(raw)
            if not isinstance(payload, dict):
                raise ValueError("input payload must be an object")
            image_base64 = payload["image_base64"]
            image_mime = payload["image_mime"]
            image_sha256 = payload["image_sha256"]
            size_bytes = payload["size_bytes"]
            if (
                not isinstance(image_base64, str)
                or not image_base64
                or not isinstance(image_mime, str)
                or not image_mime
                or not isinstance(image_sha256, str)
                or not image_sha256
                or not isinstance(size_bytes, int)
                or size_bytes <= 0
            ):
                raise ValueError("invalid input payload fields")
            return GenerationImageInput(
                image_base64=image_base64,
                image_mime=image_mime,
                image_sha256=image_sha256,
                size_bytes=size_bytes,
            )
        except ValueError, KeyError, TypeError:
            logger.warning(
                "Discarding malformed generation input for %s", generation_id
            )
            await self.delete(generation_id)
            return None

    async def delete(self, generation_id: UUID) -> None:
        try:
            await self.redis.delete(_key(generation_id))
        except RedisError:
            logger.warning(
                "Could not delete generation input for %s; TTL will expire it",
                generation_id,
            )
