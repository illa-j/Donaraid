from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from adapters.oauth import GoogleOAuthClient, TelegramOAuthClient
from domain.exceptions import GoogleAuthError, TelegramAuthError


def test_oauth_authorization_urls() -> None:
    google = GoogleOAuthClient(
        client_id="client-id",
        client_secret="client-secret",
        redirect_uri="https://app.example/auth/google/callback",
    )
    google_url = urlparse(google.authorization_url("state-1"))
    assert google_url.scheme == "https"
    assert google_url.netloc == "accounts.google.com"
    params = parse_qs(google_url.query)
    assert params["client_id"] == ["client-id"]
    assert params["redirect_uri"] == ["https://app.example/auth/google/callback"]
    assert params["response_type"] == ["code"]
    assert params["state"] == ["state-1"]
    assert params["scope"] == ["openid email profile"]

    telegram = TelegramOAuthClient(
        bot_token="123456:secret-token",
        redirect_uri="https://app.example/auth/telegram/callback",
        origin="https://app.example",
    )
    telegram_url = urlparse(telegram.authorization_url("state-2"))
    assert telegram_url.netloc == "oauth.telegram.org"
    params = parse_qs(telegram_url.query)
    assert params["bot_id"] == ["123456"]
    assert params["origin"] == ["https://app.example"]
    assert params["return_to"][0].startswith(
        "https://app.example/auth/telegram/callback?"
    )
    assert "state=state-2" in params["return_to"][0]


def test_oauth_authorization_urls_require_configuration() -> None:
    assert GoogleOAuthClient(client_id="client-id").configured is True
    assert GoogleOAuthClient(client_id="").configured is False
    assert TelegramOAuthClient(bot_token="123456:token").configured is True
    assert TelegramOAuthClient(bot_token="").configured is False
    with pytest.raises(GoogleAuthError):
        GoogleOAuthClient(client_id="").authorization_url("state")
    with pytest.raises(TelegramAuthError):
        TelegramOAuthClient(bot_token="").authorization_url("state")
    with pytest.raises(TelegramAuthError):
        TelegramOAuthClient(bot_token="not-a-bot").authorization_url("state")


async def test_google_oauth_exchange_code() -> None:
    calls: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request.content.decode())
        return httpx.Response(200, json={"id_token": "verified-id-token"})

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        oauth = GoogleOAuthClient(
            client_id="client-id",
            client_secret="client-secret",
            redirect_uri="https://app.example/callback",
            client=client,
        )
        assert await oauth.exchange_code("code-1") == "verified-id-token"
    assert "code=code-1" in calls[0]
    assert "grant_type=authorization_code" in calls[0]

    with pytest.raises(GoogleAuthError):
        await GoogleOAuthClient(client_id="client-id", client_secret="").exchange_code(
            "code-1"
        )
    with pytest.raises(GoogleAuthError):
        await GoogleOAuthClient(
            client_id="client-id", client_secret="secret"
        ).exchange_code("")


async def test_google_oauth_exchange_errors() -> None:
    async def request_with_response(response: httpx.Response):
        def handler(request: httpx.Request) -> httpx.Response:
            return response

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            oauth = GoogleOAuthClient(
                client_id="client-id",
                client_secret="client-secret",
                client=client,
            )
            return await oauth.exchange_code("code")

    with pytest.raises(GoogleAuthError):
        await request_with_response(httpx.Response(400, json={"error": "bad"}))
    with pytest.raises(GoogleAuthError):
        await request_with_response(httpx.Response(200, json={}))
    with pytest.raises(GoogleAuthError):
        await request_with_response(httpx.Response(200, content=b"bad json"))


async def test_google_oauth_exchange_with_default_http_client(monkeypatch) -> None:
    import adapters.oauth.google as google_module

    payloads: list[dict[str, str]] = []

    class FakeAsyncClient:
        def __init__(self, *args, **kwargs) -> None:
            pass

        async def __aenter__(self) -> FakeAsyncClient:
            return self

        async def __aexit__(self, *args) -> None:
            return None

        async def post(self, url: str, *, data: dict[str, str]) -> httpx.Response:
            payloads.append(data)
            return httpx.Response(200, json={"id_token": "default-token"})

    monkeypatch.setattr(google_module.httpx, "AsyncClient", FakeAsyncClient)
    oauth = GoogleOAuthClient(client_id="client-id", client_secret="secret")
    assert await oauth.exchange_code("code-default") == "default-token"
    assert payloads[0]["code"] == "code-default"
