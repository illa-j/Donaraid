from urllib.parse import parse_qs, urlparse

import httpx
from fastapi import FastAPI

from adapters.api.dependencies import (
    get_google_oauth_client,
    get_telegram_oauth_client,
    get_telegram_verifier,
)
from adapters.api.main import API_PREFIX
from domain.exceptions import GoogleAuthError, TelegramAuthError
from ports.services import TelegramAuthVerifierInterface


class FakeGoogleOAuthClient:
    def __init__(self) -> None:
        self.state: str | None = None
        self.exchanged_codes: list[str] = []
        self.error: Exception | None = None
        self.start_error: Exception | None = None

    def authorization_url(self, state: str) -> str:
        if self.start_error is not None:
            raise self.start_error
        self.state = state
        return f"https://accounts.google.com/o/oauth2/v2/auth?state={state}"

    async def exchange_code(self, code: str) -> str:
        if self.error:
            raise self.error
        self.exchanged_codes.append(code)
        return "oauth-google-sub"

    async def close(self) -> None:
        return None


class FakeTelegramOAuthClient:
    def __init__(self) -> None:
        self.state: str | None = None
        self.start_error: Exception | None = None

    def authorization_url(self, state: str) -> str:
        if self.start_error is not None:
            raise self.start_error
        self.state = state
        return f"https://oauth.telegram.org/auth?state={state}"


class FailingTelegramVerifier(TelegramAuthVerifierInterface):
    async def verify(self, payload: dict):
        raise TelegramAuthError("invalid telegram payload")

    async def close(self) -> None:
        return None


async def test_google_oauth_start_and_callback(
    client: httpx.AsyncClient,
    app: FastAPI,
) -> None:
    fake = FakeGoogleOAuthClient()
    app.dependency_overrides[get_google_oauth_client] = lambda: fake

    start = await client.get(
        f"{API_PREFIX}/users/auth/google/start",
        follow_redirects=False,
    )
    assert start.status_code == 302
    assert start.headers["location"].startswith(
        "https://accounts.google.com/o/oauth2/v2/auth"
    )
    state = parse_qs(urlparse(start.headers["location"]).query)["state"][0]
    assert start.cookies["donaraid_oauth_state"] == state
    client.cookies.clear()

    bad_state = await client.get(
        f"{API_PREFIX}/users/auth/google/callback",
        params={"code": "code-1", "state": "wrong"},
        cookies={"donaraid_oauth_state": state},
        follow_redirects=False,
    )
    assert bad_state.status_code == 400
    assert bad_state.json()["detail"] == "Invalid OAuth state"

    callback = await client.get(
        f"{API_PREFIX}/users/auth/google/callback",
        params={"code": "code-1", "state": state},
        cookies={"donaraid_oauth_state": state},
        follow_redirects=False,
    )
    assert callback.status_code == 302
    assert callback.headers["location"] == "http://localhost:3000/"
    assert "donaraid_access" in callback.cookies
    assert "donaraid_refresh" in callback.cookies
    assert fake.exchanged_codes == ["code-1"]
    client.cookies.clear()

    cookies = {
        "donaraid_access": callback.cookies["donaraid_access"],
        "donaraid_refresh": callback.cookies["donaraid_refresh"],
        "donaraid_csrf": callback.cookies["donaraid_csrf"],
    }
    me = await client.get(f"{API_PREFIX}/users/me", cookies=cookies)
    assert me.status_code == 200
    assert me.json()["google_sub"] == "oauth-google-sub"


async def test_telegram_oauth_start_and_callback(
    client: httpx.AsyncClient,
    app: FastAPI,
) -> None:
    fake = FakeTelegramOAuthClient()
    app.dependency_overrides[get_telegram_oauth_client] = lambda: fake

    start = await client.get(
        f"{API_PREFIX}/users/auth/telegram/start",
        follow_redirects=False,
    )
    assert start.status_code == 302
    assert start.headers["location"].startswith("https://oauth.telegram.org/auth")
    state = parse_qs(urlparse(start.headers["location"]).query)["state"][0]
    assert start.cookies["donaraid_oauth_state"] == state
    client.cookies.clear()

    bad_state = await client.get(
        f"{API_PREFIX}/users/auth/telegram/callback",
        params={
            "id": 5501,
            "first_name": "Alice",
            "auth_date": 0,
            "hash": "a" * 64,
            "state": "wrong",
        },
        cookies={"donaraid_oauth_state": state},
        follow_redirects=False,
    )
    assert bad_state.status_code == 400

    callback = await client.get(
        f"{API_PREFIX}/users/auth/telegram/callback",
        params={
            "id": 5501,
            "first_name": "Alice",
            "username": "alice",
            "auth_date": 0,
            "hash": "a" * 64,
            "state": state,
        },
        cookies={"donaraid_oauth_state": state},
        follow_redirects=False,
    )
    assert callback.status_code == 302
    assert "donaraid_access" in callback.cookies
    client.cookies.clear()
    cookies = {
        "donaraid_access": callback.cookies["donaraid_access"],
        "donaraid_refresh": callback.cookies["donaraid_refresh"],
        "donaraid_csrf": callback.cookies["donaraid_csrf"],
    }
    me = await client.get(f"{API_PREFIX}/users/me", cookies=cookies)
    assert me.status_code == 200
    assert me.json()["telegram_id"] == 5501


async def test_oauth_error_edges(
    client: httpx.AsyncClient,
    app: FastAPI,
) -> None:
    google = FakeGoogleOAuthClient()
    app.dependency_overrides[get_google_oauth_client] = lambda: google
    google.start_error = GoogleAuthError("not configured")
    failed_start = await client.get(
        f"{API_PREFIX}/users/auth/google/start",
        follow_redirects=False,
    )
    assert failed_start.status_code == 401

    google.start_error = None
    start = await client.get(
        f"{API_PREFIX}/users/auth/google/start",
        follow_redirects=False,
    )
    state = parse_qs(urlparse(start.headers["location"]).query)["state"][0]
    client.cookies.clear()
    google.error = GoogleAuthError("exchange failed")
    failed_callback = await client.get(
        f"{API_PREFIX}/users/auth/google/callback",
        params={"code": "broken", "state": state},
        cookies={"donaraid_oauth_state": state},
        follow_redirects=False,
    )
    assert failed_callback.status_code == 401

    telegram = FakeTelegramOAuthClient()
    app.dependency_overrides[get_telegram_oauth_client] = lambda: telegram
    telegram.start_error = TelegramAuthError("not configured")
    failed_telegram_start = await client.get(
        f"{API_PREFIX}/users/auth/telegram/start",
        follow_redirects=False,
    )
    assert failed_telegram_start.status_code == 401

    telegram.start_error = None
    telegram_start = await client.get(
        f"{API_PREFIX}/users/auth/telegram/start",
        follow_redirects=False,
    )
    telegram_state = parse_qs(urlparse(telegram_start.headers["location"]).query)[
        "state"
    ][0]
    client.cookies.clear()
    app.dependency_overrides[get_telegram_verifier] = lambda: FailingTelegramVerifier()
    failed_telegram_callback = await client.get(
        f"{API_PREFIX}/users/auth/telegram/callback",
        params={
            "id": 5601,
            "first_name": "Alice",
            "auth_date": 0,
            "hash": "a" * 64,
            "state": telegram_state,
        },
        cookies={"donaraid_oauth_state": telegram_state},
        follow_redirects=False,
    )
    assert failed_telegram_callback.status_code == 401
