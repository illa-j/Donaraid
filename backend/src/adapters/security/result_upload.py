import base64
import hashlib
import hmac
import json
import time
from uuid import UUID, uuid7

from adapters.settings import settings
from ports.services import GenerationResultSignerInterface

_PURPOSE = "generation_result"


def _b64encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


class ResultUploadTokenSigner(GenerationResultSignerInterface):
    def __init__(self, *, secret: str, ttl_seconds: int = 7200) -> None:
        if not secret:
            raise ValueError("Result upload token secret is required")
        if ttl_seconds <= 0:
            raise ValueError("Result upload token TTL must be positive")
        self._secret = secret.encode("utf-8")
        self._ttl_seconds = ttl_seconds

    def _signature(self, encoded_payload: str) -> str:
        digest = hmac.new(
            self._secret, encoded_payload.encode("ascii"), hashlib.sha256
        ).digest()
        return _b64encode(digest)

    def create_token(self, generation_id: UUID) -> str:
        payload = {
            "gid": str(generation_id),
            "purpose": _PURPOSE,
            "iat": int(time.time()),
            "exp": int(time.time()) + self._ttl_seconds,
            "jti": uuid7().hex,
        }
        encoded = _b64encode(
            json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
        )
        return f"{encoded}.{self._signature(encoded)}"

    def verify_token(self, token: str, generation_id: UUID) -> bool:
        if not isinstance(token, str) or token.count(".") != 1:
            return False
        encoded, signature = token.split(".", 1)
        if not encoded or not signature:
            return False
        try:
            expected = self._signature(encoded)
        except UnicodeEncodeError, ValueError:
            return False
        if not hmac.compare_digest(signature, expected):
            return False
        try:
            payload = json.loads(_b64decode(encoded))
        except ValueError, TypeError, json.JSONDecodeError:
            return False
        if not isinstance(payload, dict):
            return False
        if payload.get("purpose") != _PURPOSE or payload.get("gid") != str(
            generation_id
        ):
            return False
        exp = payload.get("exp")
        return isinstance(exp, int) and exp > int(time.time())


def build_result_upload_signer() -> ResultUploadTokenSigner:
    generation = settings.GENERATION_SETTINGS
    secret = (
        generation.GENERATION_RESULT_TOKEN_SECRET
        or settings.JWT_TOKEN_SETTINGS.SECRET_KEY_ACCESS
    )
    return ResultUploadTokenSigner(
        secret=secret,
        ttl_seconds=generation.GENERATION_RESULT_TOKEN_TTL_SECONDS,
    )
