import re
from collections.abc import AsyncIterator
from typing import Any
from uuid import uuid7

import httpx
import pytest_asyncio
from fastapi import FastAPI
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.api.dependencies import (
    get_google_verifier,
    get_payment_provider,
    get_telegram_verifier,
)
from adapters.api.main import API_PREFIX, create_app
from adapters.api.security import CSRF_COOKIE
from adapters.database.database_session import get_async_db
from adapters.database.repositories import AdminRepository
from domain.entities import (
    Admin,
    GoogleAccountData,
    TelegramUserData,
)
from domain.exceptions import GoogleAuthError
from ports.services import (
    GoogleAuthVerifierInterface,
    PaymentProviderInterface,
    TelegramAuthVerifierInterface,
)

_CSRF_COOKIE_RE = re.compile(r"(?:^|;\s*)" + re.escape(CSRF_COOKIE) + r"=([^;]+)")


class FakeTelegramVerifier(TelegramAuthVerifierInterface):
    async def verify(self, payload: dict) -> TelegramUserData:
        return TelegramUserData(
            telegram_id=int(payload["id"]),
            first_name=str(payload.get("first_name") or "Telegram User"),
            username=payload.get("username"),
            last_name=payload.get("last_name"),
            language_code=payload.get("language_code"),
            photo_url=payload.get("photo_url"),
        )


class FakeGoogleVerifier(GoogleAuthVerifierInterface):
    async def verify(self, credential: str) -> GoogleAccountData:
        if credential == "invalid":
            raise GoogleAuthError()
        return GoogleAccountData(
            sub=credential,
            email=f"{credential}@example.com",
            email_verified=True,
            name="Google User",
            given_name="Google",
            family_name="User",
            picture="https://cdn.example/avatar.jpg",
        )


class FakePaymentProvider(PaymentProviderInterface):
    def __init__(self) -> None:
        self.invoice_calls: list[dict[str, Any]] = []
        self.pre_checkout_answers: list[tuple[str, bool, str | None]] = []
        self.bot_id_value: int | None = 123456
        self.invoice_error: Exception | None = None

    @property
    def bot_id(self) -> int | None:
        return self.bot_id_value

    async def create_invoice_link(
        self,
        *,
        title: str,
        description: str,
        payload: str,
        stars: int,
    ) -> str:
        if self.invoice_error is not None:
            raise self.invoice_error
        self.invoice_calls.append(
            {
                "title": title,
                "description": description,
                "payload": payload,
                "stars": stars,
            }
        )
        return f"https://t.me/invoice/{len(self.invoice_calls)}"

    async def answer_pre_checkout_query(
        self,
        query_id: str,
        *,
        ok: bool,
        error_message: str | None = None,
    ) -> bool:
        self.pre_checkout_answers.append((query_id, ok, error_message))
        return True

    async def close(self) -> None:
        return None


def extract_cookies(response: httpx.Response) -> dict[str, str]:
    return dict(response.cookies)


async def _attach_csrf_header(request: httpx.Request) -> None:
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return
    if "X-CSRF-Token" in request.headers:
        return
    cookie_header = request.headers.get("cookie", "")
    match = _CSRF_COOKIE_RE.search(cookie_header)
    if match:
        request.headers["X-CSRF-Token"] = match.group(1)


def _build_client(app: FastAPI, *, with_csrf_hook: bool = True) -> httpx.AsyncClient:
    hooks = {"request": [_attach_csrf_header]} if with_csrf_hook else {}
    return httpx.AsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        event_hooks=hooks,
    )


@pytest_asyncio.fixture(loop_scope="session")
def payment_provider() -> FakePaymentProvider:
    return FakePaymentProvider()


@pytest_asyncio.fixture(loop_scope="session")
async def app(
    db_session: AsyncSession,
    payment_provider: FakePaymentProvider,
) -> FastAPI:
    app = create_app()

    async def override_get_async_db() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_async_db] = override_get_async_db
    app.dependency_overrides[get_telegram_verifier] = (
        lambda: FakeTelegramVerifier()
    )
    app.dependency_overrides[get_google_verifier] = (
        lambda: FakeGoogleVerifier()
    )
    app.dependency_overrides[get_payment_provider] = lambda: payment_provider
    return app


@pytest_asyncio.fixture(loop_scope="session")
async def client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    async with _build_client(app) as client:
        yield client


@pytest_asyncio.fixture(loop_scope="session")
async def raw_client(app: FastAPI) -> AsyncIterator[httpx.AsyncClient]:
    async with _build_client(app, with_csrf_hook=False) as client:
        yield client


@pytest_asyncio.fixture(loop_scope="session")
async def make_admin(db_session: AsyncSession):
    async def _make_admin(
        username: str = "root",
        password: str = "StrongPass1",
        is_owner: bool = True,
    ) -> Admin:
        return await AdminRepository(db_session).create(
            Admin(
                id=uuid7(),
                username=username,
                password=password,
                is_owner=is_owner,
            )
        )

    return _make_admin


@pytest_asyncio.fixture(loop_scope="session")
async def login_user(client: httpx.AsyncClient):
    async def _login_user(
        telegram_id: int,
        first_name: str = "Alice",
    ) -> tuple[dict[str, str], str]:
        response = await client.post(
            f"{API_PREFIX}/users/auth/telegram",
            json={
                "id": telegram_id,
                "first_name": first_name,
                "auth_date": 0,
                "hash": "a" * 64,
            },
        )
        assert response.status_code == 204, response.text
        cookies = extract_cookies(response)
        client.cookies.clear()
        me = await client.get(f"{API_PREFIX}/users/me", cookies=cookies)
        assert me.status_code == 200, me.text
        return cookies, me.json()["id"]

    return _login_user


@pytest_asyncio.fixture(loop_scope="session")
async def admin_cookies(
    client: httpx.AsyncClient, make_admin
) -> dict[str, str]:
    await make_admin()
    response = await client.post(
        f"{API_PREFIX}/admins/login",
        json={"username": "root", "password": "StrongPass1"},
    )
    assert response.status_code == 204, response.text
    cookies = extract_cookies(response)
    client.cookies.clear()
    return cookies


@pytest_asyncio.fixture(loop_scope="session")
async def create_character(client: httpx.AsyncClient):
    async def _create_character(
        cookies: dict[str, str],
        *,
        name: str = "Hero",
        is_public: bool = False,
    ) -> dict:
        response = await client.post(
            f"{API_PREFIX}/users/me/characters",
            cookies=cookies,
            json={
                "name": name,
                "model_url": "https://cdn.example/model.glb",
                "is_public": is_public,
            },
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _create_character


@pytest_asyncio.fixture(loop_scope="session")
async def create_animation(client: httpx.AsyncClient):
    async def _create_animation(
        cookies: dict[str, str],
        character_id: str,
        *,
        name: str = "Wave",
    ) -> dict:
        response = await client.post(
            f"{API_PREFIX}/users/me/animations",
            cookies=cookies,
            json={
                "character_id": character_id,
                "name": name,
                "file_url": "https://cdn.example/wave.glb",
            },
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _create_animation


@pytest_asyncio.fixture(loop_scope="session")
async def create_live_setup(client: httpx.AsyncClient):
    async def _create_live_setup(
        cookies: dict[str, str],
        character_id: str,
    ) -> tuple[dict, dict, dict]:
        channel_response = await client.post(
            f"{API_PREFIX}/users/me/live-channels",
            cookies=cookies,
            json={
                "platform": "tiktok_live",
                "external_channel_id": f"channel-{uuid7()}",
            },
        )
        assert channel_response.status_code == 201, channel_response.text
        overlay_response = await client.post(
            f"{API_PREFIX}/users/me/overlays",
            cookies=cookies,
            json={"character_id": character_id},
        )
        assert overlay_response.status_code == 201, overlay_response.text
        trigger_response = await client.post(
            f"{API_PREFIX}/users/me/live-triggers",
            cookies=cookies,
            json={
                "character_id": character_id,
                "platform": "tiktok_live",
                "event_type": "gift",
                "event_key": "rose",
                "event_name": "Rose",
                "line": "Aww",
            },
        )
        assert trigger_response.status_code == 201, trigger_response.text
        return (
            channel_response.json(),
            overlay_response.json(),
            trigger_response.json(),
        )

    return _create_live_setup
