import json
import logging
from uuid import UUID

from redis.asyncio import Redis
from redis.exceptions import RedisError

from domain.entities import ExtensionPairingPayload
from domain.exceptions import ServiceUnavailableError, ValidationError
from ports.services import ExtensionPairingStoreInterface

logger = logging.getLogger(__name__)
_EXTENSION_PAIRING_KEY_PREFIX = "donaraid:live:extension:pairing:"


class RedisExtensionPairingStore(ExtensionPairingStoreInterface):
    def __init__(
        self,
        redis: Redis,
        *,
        key_prefix: str = _EXTENSION_PAIRING_KEY_PREFIX,
    ) -> None:
        self._redis = redis
        self._key_prefix = key_prefix

    def _key(self, code_hash: str) -> str:
        return f"{self._key_prefix}{code_hash}"

    async def save(
        self,
        code_hash: str,
        payload: ExtensionPairingPayload,
        *,
        ttl_seconds: int,
    ) -> None:
        if ttl_seconds <= 0:
            raise ValidationError("ttl", "Pairing code TTL must be positive")
        serialized = json.dumps(
            {
                "user_id": str(payload.user_id),
                "overlay_id": str(payload.overlay_id),
            },
            separators=(",", ":"),
        )
        try:
            await self._redis.set(self._key(code_hash), serialized, ex=ttl_seconds)
        except RedisError as exc:
            raise ServiceUnavailableError(
                "Extension pairing store is unavailable"
            ) from exc

    async def consume(self, code_hash: str) -> ExtensionPairingPayload | None:
        try:
            raw = await self._redis.getdel(self._key(code_hash))
        except RedisError as exc:
            raise ServiceUnavailableError(
                "Extension pairing store is unavailable"
            ) from exc
        if raw is None:
            return None
        try:
            data = json.loads(raw)
            if not isinstance(data, dict):
                raise ValueError("pairing payload must be an object")
            user_id = UUID(str(data["user_id"]))
            overlay_id = UUID(str(data["overlay_id"]))
        except ValueError, KeyError, TypeError:
            logger.warning("Discarding malformed extension pairing payload")
            return None
        return ExtensionPairingPayload(user_id=user_id, overlay_id=overlay_id)
