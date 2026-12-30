import hashlib
import hmac
import time
from datetime import timedelta

import pytest

from adapters.oauth import TelegramAuthVerifier
from adapters.passwords import Argon2PasswordHasher
from adapters.tokens import JwtProvider
from domain.exceptions import (
    InvalidTokenError,
    TelegramAuthError,
    TokenExpiredError,
)
from domain.security import TokenManager


def _sign_telegram_payload(payload: dict, bot_token: str) -> str:
    fields = {
        key: str(value)
        for key, value in payload.items()
        if key != "hash" and value is not None
    }
    check_string = "\n".join(f"{key}={fields[key]}" for key in sorted(fields))
    secret = hashlib.sha256(bot_token.encode()).digest()
    return hmac.new(secret, check_string.encode(), hashlib.sha256).hexdigest()


def test_jwt_provider_roundtrip_and_errors() -> None:
    provider = JwtProvider()

    access = provider.create_access_token({"sub": "user-1"})
    access_payload = provider.decode_access_token(access)
    assert access_payload["sub"] == "user-1"
    assert access_payload["type"] == "access"

    refresh = provider.create_refresh_token({"sub": "user-1"})
    refresh_payload = provider.decode_refresh_token(refresh)
    assert refresh_payload["sub"] == "user-1"
    assert refresh_payload["type"] == "refresh"

    with pytest.raises(InvalidTokenError):
        provider.decode_access_token("not-a-jwt")

    with pytest.raises(InvalidTokenError):
        provider.decode_access_token(refresh)

    expired = provider.create_access_token(
        {"sub": "user-1"}, expires_delta=timedelta(seconds=-1)
    )
    with pytest.raises(TokenExpiredError):
        provider.decode_access_token(expired)


async def test_telegram_verifier_validates_signature_and_age() -> None:
    bot_token = "123456:test-telegram-bot-token"
    verifier = TelegramAuthVerifier(bot_token=bot_token)
    payload = {
        "id": 1001,
        "first_name": "Alice",
        "username": "alice",
        "auth_date": int(time.time()),
    }
    payload["hash"] = _sign_telegram_payload(payload, bot_token)

    result = await verifier.verify(payload)
    assert result.telegram_id == 1001
    assert result.first_name == "Alice"
    assert result.username == "alice"

    tampered = {**payload, "username": "mallory"}
    with pytest.raises(TelegramAuthError):
        await verifier.verify(tampered)

    outdated = {
        **payload,
        "auth_date": int(time.time()) - 7200,
    }
    outdated["hash"] = _sign_telegram_payload(outdated, bot_token)
    with pytest.raises(TelegramAuthError):
        await verifier.verify(outdated)

    unconfigured = TelegramAuthVerifier(bot_token="")
    with pytest.raises(TelegramAuthError):
        await unconfigured.verify(payload)


def test_jwt_provider_refresh_expiry_and_missing_claims() -> None:
    provider = JwtProvider()
    access = provider.create_access_token({"sub": "user-1"})
    with pytest.raises(InvalidTokenError):
        provider.decode_refresh_token(access)

    expired_refresh = provider.create_refresh_token(
        {"sub": "user-1"}, expires_delta=timedelta(seconds=-1)
    )
    with pytest.raises(TokenExpiredError):
        provider.decode_refresh_token(expired_refresh)

    missing_subject = provider.create_access_token({})
    with pytest.raises(InvalidTokenError):
        provider.decode_access_token(missing_subject)


async def test_telegram_verifier_rejects_malformed_payloads() -> None:
    bot_token = "123456:test-telegram-bot-token"
    verifier = TelegramAuthVerifier(bot_token=bot_token)
    now = int(time.time())

    def signed(data: dict) -> dict:
        data = {**data}
        data["hash"] = _sign_telegram_payload(data, bot_token)
        return data

    missing_hash = {
        "id": 1001,
        "first_name": "Alice",
        "auth_date": now,
    }
    with pytest.raises(TelegramAuthError):
        await verifier.verify(missing_hash)
    with pytest.raises(TelegramAuthError):
        await verifier.verify({**missing_hash, "hash": 123})
    with pytest.raises(TelegramAuthError):
        await verifier.verify(
            signed(
                {
                    "id": 1001,
                    "first_name": "Alice",
                    "auth_date": now + 3600,
                }
            )
        )
    with pytest.raises(TelegramAuthError):
        await verifier.verify(signed({"first_name": "Alice", "auth_date": now}))
    with pytest.raises(TelegramAuthError, match="Invalid Telegram hash"):
        await verifier.verify({**missing_hash, "hash": "z" * 64})
    with pytest.raises(TelegramAuthError, match="Invalid Telegram auth_date"):
        await verifier.verify(
            signed({"id": 1001, "first_name": "Alice", "auth_date": "bad"})
        )
    with pytest.raises(TelegramAuthError):
        await verifier.verify(signed({"id": 1001, "auth_date": now}))
    with pytest.raises(TelegramAuthError):
        await verifier.verify(
            signed(
                {
                    "id": "not-an-id",
                    "first_name": "Alice",
                    "auth_date": now,
                }
            )
        )


def test_password_hasher_and_token_manager() -> None:
    hasher = Argon2PasswordHasher()
    hashed = hasher.hash_password("StrongPass1")
    assert hashed != "StrongPass1"
    assert hasher.verify_password("StrongPass1", hashed) is True
    assert hasher.verify_password("WrongPass1", hashed) is False
    assert hasher.verify_password("StrongPass1", "not-a-hash") is False
    assert isinstance(hasher.needs_rehash(hashed), bool)

    token = TokenManager.generate_secure_token()
    assert len(token) >= 32
    hashed_token = TokenManager.hash_token(token)
    assert TokenManager.verify_token(token, hashed_token) is True
    assert TokenManager.verify_token(token, hashed_token.encode()) is True
    assert TokenManager.verify_token("wrong", hashed_token) is False
    assert TokenManager.verify_token("", hashed_token) is False
    assert TokenManager.verify_token(token, "") is False
