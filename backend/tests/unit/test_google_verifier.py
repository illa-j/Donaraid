from datetime import UTC, datetime, timedelta

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa

from adapters.oauth import GoogleIdTokenVerifier
from adapters.oauth import google as google_module
from domain.exceptions import GoogleAuthError

PRIVATE_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
PUBLIC_KEY = PRIVATE_KEY.public_key()


def _token(
    *,
    kid: str = "key-1",
    exp_delta: timedelta = timedelta(minutes=5),
    email_verified: bool | None = True,
) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": "google-sub-1",
        "email": "alice@example.com",
        "name": "Alice Example",
        "given_name": "Alice",
        "family_name": "Example",
        "picture": "https://cdn.example/avatar.jpg",
        "iss": "https://accounts.google.com",
        "aud": "test-client-id",
        "iat": now,
        "exp": now + exp_delta,
    }
    if email_verified is not None:
        payload["email_verified"] = email_verified
    return jwt.encode(payload, PRIVATE_KEY, algorithm="RS256", headers={"kid": kid})


def _verifier(monkeypatch, *, configured: bool = True) -> GoogleIdTokenVerifier:
    verifier = GoogleIdTokenVerifier(
        client_id="test-client-id" if configured else "",
        jwks_url="https://example.test/jwks",
        clock_skew_seconds=0,
    )
    monkeypatch.setattr(verifier, "_key_for", lambda _token: PUBLIC_KEY)
    return verifier


async def test_google_verifier_success_and_data_mapping(
    monkeypatch,
) -> None:
    verifier = _verifier(monkeypatch)
    assert verifier.configured is True

    result = await verifier.verify(_token())

    assert result.sub == "google-sub-1"
    assert result.email == "alice@example.com"
    assert result.email_verified is True
    assert result.name == "Alice Example"
    assert result.given_name == "Alice"
    assert result.family_name == "Example"
    assert result.picture == "https://cdn.example/avatar.jpg"


async def test_google_verifier_rejects_bad_credentials(monkeypatch) -> None:
    unconfigured = GoogleIdTokenVerifier(client_id="")
    with pytest.raises(GoogleAuthError):
        await unconfigured.verify(_token())

    verifier = _verifier(monkeypatch)
    with pytest.raises(GoogleAuthError):
        await verifier.verify("")
    with pytest.raises(GoogleAuthError):
        await verifier.verify("   ")
    with pytest.raises(GoogleAuthError):
        await verifier.verify("not-a-jwt")
    with pytest.raises(GoogleAuthError):
        await verifier.verify(_token(exp_delta=timedelta(minutes=-5)))
    with pytest.raises(GoogleAuthError):
        await verifier.verify(_token(email_verified=False))


async def test_google_verifier_rejects_unverified_missing_email(
    monkeypatch,
) -> None:
    verifier = _verifier(monkeypatch)
    token = jwt.encode(
        {
            "sub": "google-sub-2",
            "iss": "accounts.google.com",
            "aud": "test-client-id",
            "iat": datetime.now(UTC),
            "exp": datetime.now(UTC) + timedelta(minutes=5),
        },
        PRIVATE_KEY,
        algorithm="RS256",
        headers={"kid": "key-1"},
    )
    result = await verifier.verify(token)
    assert result.email is None
    assert result.email_verified is False


def test_google_verifier_resolves_and_caches_signing_keys(
    monkeypatch,
) -> None:
    class SigningKey:
        key_id = "key-1"
        key = PUBLIC_KEY

    class FakeJWKSClient:
        signing_key_calls = 0

        def get_signing_keys(self, refresh: bool = False):
            return [SigningKey()]

        def get_signing_key(self, kid: str):
            type(self).signing_key_calls += 1
            if kid == "key-1":
                return SigningKey()
            raise KeyError(kid)

    fake_client = FakeJWKSClient()
    monkeypatch.setattr(
        google_module,
        "PyJWKClient",
        lambda *_args, **_kwargs: fake_client,
    )
    monkeypatch.setattr(google_module.time, "monotonic", lambda: 1000.0)
    verifier = GoogleIdTokenVerifier(
        client_id="test-client-id",
        jwks_url="https://example.test/jwks",
    )
    assert verifier._key_for(_token()) is PUBLIC_KEY
    assert FakeJWKSClient.signing_key_calls == 1

    unknown = _token(kid="unknown")
    with pytest.raises(GoogleAuthError):
        verifier._key_for(unknown)
    with pytest.raises(GoogleAuthError):
        verifier._key_for(unknown)
    assert FakeJWKSClient.signing_key_calls == 2

    token_without_kid = jwt.encode(
        {"sub": "google-sub", "iss": "https://accounts.google.com"},
        PRIVATE_KEY,
        algorithm="RS256",
    )
    with pytest.raises(GoogleAuthError, match="Missing Google signing key id"):
        verifier._key_for(token_without_kid)


async def test_google_verifier_rejects_empty_subject(monkeypatch) -> None:
    verifier = _verifier(monkeypatch)
    now = datetime.now(UTC)
    token = jwt.encode(
        {
            "sub": "",
            "iss": "https://accounts.google.com",
            "aud": "test-client-id",
            "iat": now,
            "exp": now + timedelta(minutes=5),
        },
        PRIVATE_KEY,
        algorithm="RS256",
        headers={"kid": "key-1"},
    )
    with pytest.raises(GoogleAuthError, match="no subject"):
        await verifier.verify(token)
