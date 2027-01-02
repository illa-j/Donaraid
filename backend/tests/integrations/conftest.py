import io
import re
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any
from uuid import UUID, uuid7

import httpx
import pytest
import pytest_asyncio
from fastapi import FastAPI
from PIL import Image
from sqlalchemy.ext.asyncio import AsyncSession

from adapters.api.dependencies import (
    get_google_verifier,
    get_payment_provider,
    get_telegram_verifier,
)
from adapters.api.dependencies.generation import (
    get_generation_dispatch_queue,
    get_generation_input_buffer,
)
from adapters.api.dependencies.live import (
    get_extension_pairing_store,
    get_overlay_notifier,
)
from adapters.api.dependencies.storage import get_object_storage
from adapters.api.main import API_PREFIX, create_app
from adapters.api.security import CSRF_COOKIE
from adapters.bot import build_bot, build_dispatcher
from adapters.bot.container import BotContainer, BotServices
from adapters.database import DatabaseManager, get_async_db
from adapters.database.repositories import (
    AdminRepository,
    CharacterRepository,
    WalletRepository,
)
from domain.entities import (
    Admin,
    ExtensionPairingPayload,
    GoogleAccountData,
    StarsTransaction,
    StoredObject,
    TelegramUserData,
)
from domain.exceptions import GoogleAuthError
from ports.services import (
    ExtensionPairingStoreInterface,
    GenerationDispatchQueueInterface,
    GenerationInputBufferInterface,
    GoogleAuthVerifierInterface,
    ObjectStorageInterface,
    PaymentProviderInterface,
    TelegramAuthVerifierInterface,
)
from tests.support import BotTestRuntime, FakeBotSession, FakePaymentRetryQueue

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


class FakeOverlayNotifier:
    def __init__(self) -> None:
        self.overlay_ids: list = []

    async def notify(self, overlay_id) -> None:
        self.overlay_ids.append(overlay_id)


class FakeExtensionPairingStore(ExtensionPairingStoreInterface):
    def __init__(self) -> None:
        self.items: dict[str, ExtensionPairingPayload] = {}
        self.ttls: dict[str, int] = {}
        self.fail = False

    async def save(
        self,
        code_hash: str,
        payload: ExtensionPairingPayload,
        *,
        ttl_seconds: int,
    ) -> None:
        if self.fail:
            from domain.exceptions import ServiceUnavailableError

            raise ServiceUnavailableError("pairing store unavailable")
        self.items[code_hash] = payload
        self.ttls[code_hash] = ttl_seconds

    async def consume(self, code_hash: str) -> ExtensionPairingPayload | None:
        if self.fail:
            from domain.exceptions import ServiceUnavailableError

            raise ServiceUnavailableError("pairing store unavailable")
        return self.items.pop(code_hash, None)


class FakePaymentProvider(PaymentProviderInterface):
    def __init__(self) -> None:
        self.invoice_calls: list[dict[str, Any]] = []
        self.pre_checkout_answers: list[tuple[str, bool, str | None]] = []
        self.bot_id_value: int | None = 123456
        self.invoice_error: Exception | None = None
        self.star_transactions: list[StarsTransaction] = []
        self.star_transactions_error: Exception | None = None
        self.star_transaction_calls: list[tuple[int, int]] = []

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

    async def get_star_transactions(
        self, offset: int = 0, limit: int = 100
    ) -> list[StarsTransaction]:
        if self.star_transactions_error is not None:
            raise self.star_transactions_error
        self.star_transaction_calls.append((offset, limit))
        return self.star_transactions[offset : offset + limit]

    async def close(self) -> None:
        return None


class FakeObjectStorage(ObjectStorageInterface):
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.content_types: dict[str, str] = {}
        self.deleted_prefixes: list[str] = []
        self.fail_put = False
        self.fail_get = False

    async def put_bytes(
        self, key: str, data: bytes, *, content_type: str
    ) -> StoredObject:
        if self.fail_put:
            from domain.exceptions import StorageError

            raise StorageError("Object storage unavailable")
        self.objects[key] = data
        self.content_types[key] = content_type
        return StoredObject(key=key, public_url=self.public_url(key))

    async def get_bytes(self, key: str) -> bytes:
        if self.fail_get or key not in self.objects:
            from domain.exceptions import StorageError

            raise StorageError("Object not found")
        return self.objects[key]

    async def delete_prefix(self, prefix: str) -> int:
        self.deleted_prefixes.append(prefix)
        keys = [key for key in self.objects if key.startswith(prefix)]
        for key in keys:
            self.objects.pop(key, None)
        return len(keys)

    def public_url(self, key: str) -> str:
        return f"https://cdn.test/{key}"

    def key_from_url(self, url: str) -> str | None:
        prefix = "https://cdn.test/"
        if url.startswith(prefix):
            return url[len(prefix) :]
        return None


class FakeGenerationInputBuffer(GenerationInputBufferInterface):
    def __init__(self) -> None:
        self.items: dict = {}
        self.ttls: dict = {}
        self.fail_store = False
        self.fail_load = False

    async def store(self, generation_id, payload, *, ttl_seconds: int) -> None:
        if self.fail_store:
            from domain.exceptions import ServiceUnavailableError

            raise ServiceUnavailableError("Generation input buffer unavailable")
        self.items[generation_id] = payload
        self.ttls[generation_id] = ttl_seconds

    async def load(self, generation_id):
        if self.fail_load:
            from domain.exceptions import ServiceUnavailableError

            raise ServiceUnavailableError("Generation input buffer unavailable")
        return self.items.get(generation_id)

    async def delete(self, generation_id) -> None:
        self.items.pop(generation_id, None)


class FakeGenerationDispatchQueue(GenerationDispatchQueueInterface):
    def __init__(self) -> None:
        self.ids: list = []
        self.fail = False

    async def enqueue(self, generation_id) -> None:
        if self.fail:
            from domain.exceptions import ServiceUnavailableError

            raise ServiceUnavailableError("queue down")
        self.ids.append(generation_id)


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


class TestAsyncClient(httpx.AsyncClient):
    """Compatibility wrapper for per-request cookies in tests.

    httpx deprecates passing ``cookies=`` to every request. Keep the test API
    concise while applying the cookies to the client jar for the request and
    preserving response cookie persistence semantics.
    """

    async def request(
        self,
        method: str,
        url: httpx.URL | str,
        *,
        cookies: httpx._types.CookieTypes | None = None,
        **kwargs: Any,
    ) -> httpx.Response:
        if cookies is None:
            return await super().request(method, url, **kwargs)
        saved = self.cookies
        merged = httpx.Cookies(saved)
        merged.update(cookies)
        self.cookies = merged
        try:
            response = await super().request(method, url, **kwargs)
        finally:
            self.cookies = saved
        saved.extract_cookies(response)
        return response


def _build_client(app: FastAPI, *, with_csrf_hook: bool = True) -> TestAsyncClient:
    hooks = {"request": [_attach_csrf_header]} if with_csrf_hook else {}
    return TestAsyncClient(
        transport=httpx.ASGITransport(app=app),
        base_url="http://test",
        event_hooks=hooks,
    )


@pytest.fixture
def payment_provider() -> FakePaymentProvider:
    return FakePaymentProvider()


@pytest.fixture
def extension_pairing_store() -> FakeExtensionPairingStore:
    return FakeExtensionPairingStore()


@pytest.fixture
def fake_object_storage() -> FakeObjectStorage:
    return FakeObjectStorage()


@pytest.fixture
def generation_input_buffer() -> FakeGenerationInputBuffer:
    return FakeGenerationInputBuffer()


@pytest.fixture
def generation_dispatch_queue() -> FakeGenerationDispatchQueue:
    return FakeGenerationDispatchQueue()


@pytest_asyncio.fixture(loop_scope="session")
async def app(
    db_session: AsyncSession,
    payment_provider: FakePaymentProvider,
    fake_object_storage: FakeObjectStorage,
    generation_input_buffer: FakeGenerationInputBuffer,
    generation_dispatch_queue: FakeGenerationDispatchQueue,
    extension_pairing_store: FakeExtensionPairingStore,
) -> FastAPI:
    app = create_app()

    async def override_get_async_db() -> AsyncIterator[AsyncSession]:
        yield db_session

    app.dependency_overrides[get_async_db] = override_get_async_db
    app.dependency_overrides[get_telegram_verifier] = lambda: FakeTelegramVerifier()
    app.dependency_overrides[get_google_verifier] = lambda: FakeGoogleVerifier()
    app.dependency_overrides[get_payment_provider] = lambda: payment_provider
    app.dependency_overrides[get_overlay_notifier] = lambda: FakeOverlayNotifier()
    app.dependency_overrides[get_extension_pairing_store] = lambda: (
        extension_pairing_store
    )
    app.dependency_overrides[get_object_storage] = lambda: fake_object_storage
    app.dependency_overrides[get_generation_input_buffer] = lambda: (
        generation_input_buffer
    )
    app.dependency_overrides[get_generation_dispatch_queue] = lambda: (
        generation_dispatch_queue
    )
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
async def create_admin(db: DatabaseManager):
    async def _create_admin(
        username: str = "root",
        password: str = "StrongPass1",
        is_owner: bool = True,
    ) -> Admin:
        return await AdminRepository(db).create(
            Admin(
                id=uuid7(),
                username=username,
                password=password,
                is_owner=is_owner,
            )
        )

    return _create_admin


@pytest_asyncio.fixture(loop_scope="session")
async def login_admin(client: httpx.AsyncClient):
    async def _login_admin(
        username: str = "root",
        password: str = "StrongPass1",
    ) -> dict[str, str]:
        response = await client.post(
            f"{API_PREFIX}/admins/login",
            json={"username": username, "password": password},
        )
        assert response.status_code == 204, response.text
        cookies = extract_cookies(response)
        client.cookies.clear()
        return cookies

    return _login_admin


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
async def admin_cookies(create_admin, login_admin) -> dict[str, str]:
    await create_admin()
    return await login_admin()


@pytest_asyncio.fixture(loop_scope="session")
async def fund_user(db: DatabaseManager):
    wallets = WalletRepository(db)

    async def _fund(user_id: str, credits: int = 1000) -> None:
        await wallets.credit(
            UUID(user_id),
            credits,
            description="Test credits",
        )
        await db.commit()

    return _fund


@pytest_asyncio.fixture(loop_scope="session")
async def create_character(client: httpx.AsyncClient, db: DatabaseManager):
    repository = CharacterRepository(db)

    async def _create_character(
        cookies: dict[str, str],
        *,
        name: str = "Hero",
        is_public: bool = False,
        is_rigged: bool = False,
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
        created = response.json()
        if is_rigged:
            entity = await repository.get_by_id(UUID(created["id"]))
            assert entity is not None
            await repository.update(
                entity,
                is_rigged=True,
                rigged_model_url="https://cdn.example/rigged.glb",
                rig_fbx_url="https://cdn.example/rigged.fbx",
            )
            await db.commit()
            refreshed = await client.get(
                f"{API_PREFIX}/users/me/characters/{created['id']}",
                cookies=cookies,
            )
            assert refreshed.status_code == 200, refreshed.text
            return refreshed.json()
        return created

    return _create_character


@pytest.fixture
def generation_photo_bytes() -> bytes:
    output = io.BytesIO()
    Image.new("RGB", (128, 128), color=(20, 100, 200)).save(output, format="PNG")
    return output.getvalue()


@pytest_asyncio.fixture(loop_scope="session")
async def create_character_generation(
    client: httpx.AsyncClient, generation_photo_bytes: bytes
):
    async def _create_character_generation(
        cookies: dict[str, str],
        *,
        prompt: str = "Hero",
        idempotency_key: str | None = None,
    ) -> dict:
        headers = (
            {"Idempotency-Key": idempotency_key}
            if idempotency_key is not None
            else None
        )
        response = await client.post(
            f"{API_PREFIX}/users/me/generations/character",
            cookies=cookies,
            data={"provider": "hunyuan", "prompt": prompt},
            files={"image": ("photo.png", generation_photo_bytes, "image/png")},
            headers=headers,
        )
        assert response.status_code == 201, response.text
        return response.json()

    return _create_character_generation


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
            json={
                "character_id": character_id,
                "channel_id": channel_response.json()["id"],
            },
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


@pytest_asyncio.fixture(loop_scope="session")
async def bot_runtime(
    db: DatabaseManager,
    payment_provider: FakePaymentProvider,
) -> AsyncIterator[BotTestRuntime]:
    session = FakeBotSession()
    bot = build_bot("123456:TEST", session=session)
    container = BotContainer(provider=payment_provider)
    services = container.services_for(db)

    @asynccontextmanager
    async def services_scope() -> AsyncIterator[BotServices]:
        yield services

    retry_queue = FakePaymentRetryQueue()
    dispatcher = build_dispatcher(
        services_scope,
        throttle_seconds=0,
        payment_retry_queue=retry_queue,
    )
    runtime = BotTestRuntime(
        bot=bot,
        dispatcher=dispatcher,
        session=session,
        services=services,
        payment_retry_queue=retry_queue,
    )
    try:
        yield runtime
    finally:
        await bot.session.close()
        await container.close()
