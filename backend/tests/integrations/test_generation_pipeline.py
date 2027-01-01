import base64
import dataclasses
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid7

import pytest
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from adapters.database import DatabaseManager
from adapters.database.models import CharacterModel, GenerationModel
from adapters.database.repositories import (
    AnimationRepository,
    CharacterRepository,
    GenerationRepository,
    UserRepository,
    WalletRepository,
)
from adapters.security import ResultUploadTokenSigner
from adapters.settings import GenerationSettings
from domain.entities import (
    Character,
    Generation,
    GenerationDraft,
    GenerationImageInput,
    GenerationResultUpload,
    ProviderJobStatus,
    StoredObject,
    User,
    Wallet,
)
from domain.enums import GenerationStatus, GenerationType
from domain.exceptions import (
    ConflictError,
    DuplicateIdempotencyKeyError,
    GenerationProviderError,
    InsufficientBalanceError,
    NotFoundError,
    ServiceUnavailableError,
    StorageError,
    UnauthorizedError,
    ValidationError,
)
from domain.policies.generation import GenerationRuntimePolicy
from domain.services.generation_pipeline import GenerationPipelineService
from domain.validators.generation_artifacts import validate_artifact_bytes
from ports.services import (
    GenerationInputBufferInterface,
    GenerationProviderInterface,
    GenerationResultSignerInterface,
    ObjectStorageInterface,
)

GLB = b"glTF" + b"\x00" * 16
FBX = b"Kaydara FBX Binary  \x00" + b"\x00" * 8
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 8


class FakeGenerationProvider(GenerationProviderInterface):
    def __init__(self) -> None:
        self.submitted: list[tuple[str, dict[str, object]]] = []
        self.submit_error: Exception | None = None
        self.status_error: Exception | None = None
        self.status_results: list[ProviderJobStatus] = []

    async def submit(self, task: str, payload: dict[str, object]) -> str:
        if self.submit_error is not None:
            raise self.submit_error
        self.submitted.append((task, payload))
        return f"job-{len(self.submitted)}"

    async def status(self, job_id: str) -> ProviderJobStatus:
        if self.status_error is not None:
            raise self.status_error
        if self.status_results:
            return self.status_results.pop(0)
        return ProviderJobStatus(job_id=job_id, status="in_queue")


class MemoryInputBuffer(GenerationInputBufferInterface):
    def __init__(self) -> None:
        self.items: dict[UUID, GenerationImageInput] = {}
        self.ttls: dict[UUID, int] = {}
        self.fail_store = False
        self.fail_load = False
        self.fail_delete = False

    async def store(
        self,
        generation_id: UUID,
        payload: GenerationImageInput,
        *,
        ttl_seconds: int,
    ) -> None:
        if self.fail_store:
            raise ServiceUnavailableError("Generation input buffer unavailable")
        self.items[generation_id] = payload
        self.ttls[generation_id] = ttl_seconds

    async def load(self, generation_id: UUID) -> GenerationImageInput | None:
        if self.fail_load:
            raise ServiceUnavailableError("Generation input buffer unavailable")
        return self.items.get(generation_id)

    async def delete(self, generation_id: UUID) -> None:
        if self.fail_delete:
            raise RuntimeError("delete failed")
        self.items.pop(generation_id, None)


class MemoryStorage(ObjectStorageInterface):
    def __init__(self) -> None:
        self.objects: dict[str, bytes] = {}
        self.content_types: dict[str, str] = {}
        self.deleted_prefixes: list[str] = []
        self.fail_put = False
        self.fail_get = False
        self.fail_delete = False

    async def put_bytes(
        self, key: str, data: bytes, *, content_type: str
    ) -> StoredObject:
        if self.fail_put:
            raise StorageError("storage down")
        self.objects[key] = data
        self.content_types[key] = content_type
        return StoredObject(key=key, public_url=self.public_url(key))

    async def get_bytes(self, key: str) -> bytes:
        if self.fail_get or key not in self.objects:
            raise StorageError("Object not found")
        return self.objects[key]

    async def delete_prefix(self, prefix: str) -> int:
        if self.fail_delete:
            raise StorageError("delete failed")
        self.deleted_prefixes.append(prefix)
        keys = [key for key in self.objects if key.startswith(prefix)]
        for key in keys:
            self.objects.pop(key, None)
        return len(keys)

    def public_url(self, key: str) -> str:
        return f"https://cdn.example/{key}"

    def key_from_url(self, url: str) -> str | None:
        prefix = "https://cdn.example/"
        if url.startswith(prefix):
            return url[len(prefix) :]
        return None


class MemorySigner(GenerationResultSignerInterface):
    def __init__(self) -> None:
        self._delegate = ResultUploadTokenSigner(secret="test-secret", ttl_seconds=60)

    def create_token(self, generation_id: UUID) -> str:
        return self._delegate.create_token(generation_id)

    def verify_token(self, token: str, generation_id: UUID) -> bool:
        return self._delegate.verify_token(token, generation_id)


def make_config(**overrides: object) -> GenerationSettings:
    defaults: dict[str, object] = {
        "CHARACTER_HUNYUAN_COST_CREDITS": 40,
        "ANIMATION_COST_CREDITS": 25,
        "ANIMATION_DURATION_MIN_SECONDS": 2,
        "ANIMATION_DURATION_MAX_SECONDS": 10,
        "ANIMATION_DURATION_DEFAULT_SECONDS": 3,
        "MAX_PROMPT_LENGTH": 1024,
        "MAX_CLIP_NAME_LENGTH": 40,
        "RUNPOD_ENDPOINT_ID": "ep-1",
    }
    defaults.update(overrides)
    return GenerationSettings(**defaults)  # type: ignore[arg-type]


async def create_user(db: DatabaseManager, *, credits: int = 0) -> User:
    user = await UserRepository(db).create(
        User(id=uuid7(), first_name="Alice", telegram_id=uuid7().int % 1_000_000)
    )
    await WalletRepository(db).create(Wallet(id=uuid7(), user_id=user.id, balance=0))
    if credits:
        await WalletRepository(db).credit(user.id, credits, description="Test credits")
    await db.commit()
    return user


def make_service(
    db: DatabaseManager,
    *,
    provider: FakeGenerationProvider | None = None,
    config: GenerationSettings | None = None,
    input_buffer: MemoryInputBuffer | None = None,
    storage: MemoryStorage | None = None,
    signer: GenerationResultSignerInterface | None = None,
    max_inline_asset_bytes: int = 1024 * 1024,
) -> tuple[
    GenerationPipelineService,
    FakeGenerationProvider,
    MemoryInputBuffer,
    MemoryStorage,
]:
    generation_provider = provider or FakeGenerationProvider()
    buffer = input_buffer or MemoryInputBuffer()
    object_storage = storage or MemoryStorage()
    service = GenerationPipelineService(
        GenerationRepository(db),
        CharacterRepository(db),
        AnimationRepository(db),
        WalletRepository(db),
        generation_provider,
        db,
        policy=(config or make_config()).policy(),
        input_buffer=buffer,
        storage=object_storage,
        result_signer=signer or MemorySigner(),
        runtime_policy=GenerationRuntimePolicy(
            result_upload_base_url="https://api.test",
            input_ttl_seconds=600,
            max_inline_asset_bytes=max_inline_asset_bytes,
        ),
    )
    return service, generation_provider, buffer, object_storage


async def wallet_balance(db: DatabaseManager, user_id: UUID) -> int:
    wallet = await WalletRepository(db).get_by_user_id(user_id)
    assert wallet is not None
    return wallet.balance


def image_bytes(data: bytes = b"img") -> str:
    return base64.b64encode(data).decode("ascii")


def character_draft(**overrides: object) -> GenerationDraft:
    data: dict[str, object] = {
        "type": GenerationType.CHARACTER,
        "provider": "hunyuan",
        "prompt": "A mint moon robot",
        "input_image": GenerationImageInput(
            image_base64=image_bytes(),
            image_mime="image/jpeg",
            image_sha256="abc",
            size_bytes=3,
        ),
    }
    data.update(overrides)
    return GenerationDraft(**data)  # type: ignore[arg-type]


def animation_draft(character: UUID | None, **overrides: object) -> GenerationDraft:
    data: dict[str, object] = {
        "type": GenerationType.ANIMATION,
        "prompt": "Wave hello",
        "character_id": character,
        "duration_seconds": 3,
        "clip_name": "wave_hello",
        "is_loop": False,
    }
    data.update(overrides)
    return GenerationDraft(**data)  # type: ignore[arg-type]


async def rigged_character(
    db: DatabaseManager,
    user_id: UUID,
    *,
    is_rigged: bool = True,
    storage: MemoryStorage | None = None,
) -> Character:
    if storage is not None:
        storage.objects["generations/char/rigged.glb"] = GLB
        storage.objects["generations/char/rigged.fbx"] = FBX
    return await CharacterRepository(db).create(
        Character(
            id=uuid7(),
            user_id=user_id,
            name="Rigged",
            model_url="https://cdn.example/generations/char/rigged.glb",
            rigged_model_url=(
                "https://cdn.example/generations/char/rigged.glb" if is_rigged else None
            ),
            rig_fbx_url=(
                "https://cdn.example/generations/char/rigged.fbx" if is_rigged else None
            ),
            is_rigged=is_rigged,
            asset_meta={
                "rigged_model_key": "generations/char/rigged.glb",
                "rig_fbx_key": "generations/char/rigged.fbx",
            },
        )
    )


def upload(
    *,
    files: dict[str, bytes] | None = None,
    meta: dict[str, object] | None = None,
) -> GenerationResultUpload:
    return GenerationResultUpload(
        files=files if files is not None else {},
        meta=meta if meta is not None else {},
    )


async def test_create_character_generation_validation_and_debit(
    db: DatabaseManager,
) -> None:
    service, _provider, buffer, _storage = make_service(
        db, config=make_config(MAX_PROMPT_LENGTH=20)
    )
    options = service.options()
    assert len(options["character_providers"]) == 1  # type: ignore[arg-type]
    user = await create_user(db, credits=0)

    with pytest.raises(InsufficientBalanceError) as exc:
        await service.create_for_user(user.id, character_draft())
    assert "Not enough credits" in exc.value.message
    assert await wallet_balance(db, user.id) == 0
    assert await GenerationRepository(db).list_by_user(user.id) == []
    assert buffer.items == {}

    invalid_drafts = [
        character_draft(prompt=""),
        character_draft(prompt="x" * 21),
        character_draft(provider="bad"),
        character_draft(provider="hy3d36"),
        character_draft(input_image=None),
        character_draft(input_image_url="https://cdn.example/ref.png"),
        character_draft(clip_name="wave"),
        character_draft(
            input_image=GenerationImageInput(
                image_base64="", image_mime="", image_sha256="", size_bytes=0
            )
        ),
    ]
    for draft in invalid_drafts:
        with pytest.raises(ValidationError):
            await service.create_for_user(user.id, draft)

    buffer.fail_store = True
    with pytest.raises(ServiceUnavailableError):
        await service.create_for_user(user.id, character_draft())
    assert await GenerationRepository(db).list_by_user(user.id) == []
    buffer.fail_store = False

    await WalletRepository(db).credit(user.id, 100, description="Top up")
    await db.commit()
    created = await service.create_character_for_user(
        user.id, character_draft(), idempotency_key=" key-1 "
    )
    assert created.type is GenerationType.CHARACTER
    assert created.status is GenerationStatus.PENDING
    assert created.provider == "hunyuan"
    assert created.credits_spent == 40
    assert created.progress == 0
    assert created.seed is not None
    assert created.idempotency_key == "key-1"
    assert created.input_image_url is None
    assert buffer.ttls[created.id] == 600
    assert await wallet_balance(db, user.id) == 60

    same = await service.create_character_for_user(
        user.id, character_draft(), idempotency_key=" key-1 "
    )
    assert same.id == created.id
    assert await wallet_balance(db, user.id) == 60
    assert len(buffer.items) == 1

    with pytest.raises(ValidationError, match="128"):
        await service.create_character_for_user(
            user.id, character_draft(), idempotency_key="x" * 129
        )
    unkeyed = await service.create_character_for_user(
        user.id, character_draft(), idempotency_key="   "
    )
    assert unkeyed.idempotency_key is None


async def test_character_idempotency_race_returns_existing_without_second_debit(
    db: DatabaseManager, monkeypatch
) -> None:
    service, _provider, buffer, _storage = make_service(db)
    user = await create_user(db, credits=100)
    key = "race-key"
    existing = await GenerationRepository(db).create(
        Generation(
            id=uuid7(),
            user_id=user.id,
            type=GenerationType.CHARACTER,
            status=GenerationStatus.PENDING,
            prompt="Existing",
            provider="hunyuan",
            credits_spent=40,
            idempotency_key=key,
        )
    )
    await db.commit()
    repository = GenerationRepository(db)
    original_find = repository.find_by_idempotency_key
    calls = {"count": 0}

    async def find_after_race(user_id: UUID, idempotency_key: str):
        calls["count"] += 1
        if calls["count"] == 1:
            return None
        return await original_find(user_id, idempotency_key)

    monkeypatch.setattr(repository, "find_by_idempotency_key", find_after_race)
    service.repository = repository
    service.lifecycle.repository = repository
    returned = await service.create_character_for_user(
        user.id, character_draft(), idempotency_key=key
    )
    assert returned.id == existing.id
    assert await wallet_balance(db, user.id) == 100
    assert buffer.items == {}


async def test_create_animation_generation_validation_retry_and_dispatch(
    db: DatabaseManager,
) -> None:
    service, provider, _buffer, storage = make_service(db)
    user = await create_user(db, credits=100)
    other = await create_user(db, credits=100)
    unrigged = await rigged_character(db, user.id, is_rigged=False)
    foreign = await rigged_character(db, other.id, storage=storage)
    await db.commit()

    with pytest.raises(ValidationError):
        await service.create_for_user(user.id, animation_draft(unrigged.id))
    with pytest.raises(NotFoundError):
        await service.create_for_user(user.id, animation_draft(foreign.id))
    with pytest.raises(ValidationError):
        await service.create_for_user(
            user.id, animation_draft(foreign.id, provider="hunyuan")
        )
    with pytest.raises(ValidationError):
        await service.create_for_user(
            user.id, animation_draft(foreign.id, character_id=None)
        )
    rigged = await rigged_character(db, user.id, storage=storage)
    await db.commit()
    for overrides in (
        {"duration_seconds": None},
        {"duration_seconds": 1},
        {"duration_seconds": 11},
        {"clip_name": ""},
        {"clip_name": "Bad Name"},
        {"clip_name": "a" * 41},
    ):
        with pytest.raises(ValidationError):
            await service.create_for_user(
                user.id, animation_draft(rigged.id, **overrides)
            )
    created = await service.create_for_user(
        user.id, animation_draft(rigged.id, is_loop=None)
    )
    assert created.type is GenerationType.ANIMATION
    assert created.provider == "hymotion"
    assert created.credits_spent == 25
    assert created.duration_seconds == 3
    assert created.clip_name == "wave_hello"
    assert created.is_loop is False
    assert await wallet_balance(db, user.id) == 75

    dispatched = await service.dispatch_generation(created.id)
    assert dispatched is not None
    assert dispatched.status is GenerationStatus.QUEUED
    assert dispatched.runpod_job_id == "job-1"
    assert dispatched.runpod_endpoint_id == "ep-1"
    assert dispatched.stage == "submitted"
    task, payload = provider.submitted[0]
    assert task == "animation_generate"
    assert payload["generation_id"] == str(created.id)
    assert payload["character_glb_base64"] == base64.b64encode(GLB).decode("ascii")
    assert payload["character_fbx_base64"] == base64.b64encode(FBX).decode("ascii")
    assert payload["duration"] == 3
    assert payload["clip_name"] == "wave_hello"
    assert payload["loop"] is False
    upload_url = payload["result_upload_url"]
    assert isinstance(upload_url, str)
    assert upload_url.startswith(
        f"https://api.test/api/v1/internal/generations/{created.id}/result"
    )
    assert "result_upload_token" in payload
    assert "character_glb_url" not in payload
    again = await service.dispatch_generation(created.id)
    assert again is not None
    assert len(provider.submitted) == 1

    # Animation retry is allowed and charges again; character retry is not.
    await service.fail_generation(created.id, "failed")
    retried = await service.retry_for_user(user.id, created.id)
    assert retried.id != created.id
    assert retried.type is GenerationType.ANIMATION
    assert await wallet_balance(db, user.id) == 50

    char = await service.create_for_user(user.id, character_draft())
    await service.fail_generation(char.id, "failed")
    with pytest.raises(ValidationError, match="Upload a new photo"):
        await service.retry_for_user(user.id, char.id)
    with pytest.raises(NotFoundError):
        await service.retry_for_user(other.id, char.id)
    with pytest.raises(ConflictError):
        await service.retry_for_user(user.id, retried.id)


async def test_character_dispatch_failures_and_retry_without_refund(
    db: DatabaseManager,
) -> None:
    service, provider, buffer, _storage = make_service(db)
    user = await create_user(db, credits=1000)

    created = await service.create_for_user(user.id, character_draft())
    assert created.id in buffer.items
    dispatched = await service.dispatch_generation(created.id)
    assert dispatched is not None
    assert dispatched.status is GenerationStatus.QUEUED
    assert dispatched.runpod_job_id == "job-1"
    task, payload = provider.submitted[0]
    assert task == "character_generate"
    assert payload["generation_id"] == str(created.id)
    assert payload["input_image_base64"] == image_bytes()
    assert payload["image_mime"] == "image/jpeg"
    assert payload["generate_rig"] is True
    assert isinstance(payload["idle"], dict)
    assert "image_url" not in payload
    upload_url = payload["result_upload_url"]
    assert isinstance(upload_url, str)
    assert upload_url.startswith("https://api.test/")
    assert created.id not in buffer.items

    expired = await service.create_for_user(user.id, character_draft())
    buffer.items.pop(expired.id, None)
    timed_out = await service.dispatch_generation(expired.id)
    assert timed_out is not None
    assert timed_out.status is GenerationStatus.TIMED_OUT
    assert "expired" in (timed_out.error or "").lower()
    assert len(provider.submitted) == 1

    balance_before = await wallet_balance(db, user.id)
    provider.submit_error = GenerationProviderError("runpod down")
    submit_fail = await service.create_for_user(user.id, character_draft())
    failed_submit = await service.dispatch_generation(submit_fail.id)
    assert failed_submit is not None
    assert failed_submit.status is GenerationStatus.FAILED
    assert await wallet_balance(db, user.id) == balance_before - 40
    assert submit_fail.id not in buffer.items
    provider.submit_error = None

    buffer.fail_load = True
    load_fail = await service.create_for_user(user.id, character_draft())
    failed_load = await service.dispatch_generation(load_fail.id)
    assert failed_load is not None
    assert failed_load.status is GenerationStatus.FAILED
    buffer.fail_load = False

    # Lost claim race leaves the generation untouched.
    pending = await service.create_for_user(user.id, character_draft())

    async def no_claim(_generation_id: UUID) -> bool:
        return False

    service.repository.claim_for_submit = no_claim  # type: ignore[method-assign]
    race = await service.dispatch_generation(pending.id)
    assert race is not None
    assert race.status is GenerationStatus.PENDING
    assert await service.dispatch_generation(UUID(int=0)) is None


async def test_animation_dispatch_missing_or_large_assets(
    db: DatabaseManager,
) -> None:
    service, provider, _buffer, storage = make_service(db, max_inline_asset_bytes=4)
    user = await create_user(db, credits=1000)
    rigged = await rigged_character(db, user.id, storage=storage)
    await db.commit()
    animation = await service.create_for_user(user.id, animation_draft(rigged.id))
    too_large = await service.dispatch_generation(animation.id)
    assert too_large is not None
    assert too_large.status is GenerationStatus.FAILED
    assert provider.submitted == []

    service.dispatcher.runtime_policy = dataclasses.replace(
        service.dispatcher.runtime_policy, max_inline_asset_bytes=1024
    )
    storage.fail_get = True
    broken = await service.create_for_user(user.id, animation_draft(rigged.id))
    failed = await service.dispatch_generation(broken.id)
    assert failed is not None
    assert failed.status is GenerationStatus.FAILED
    storage.fail_get = False

    # Missing rig URLs fails animation dispatch without refund.
    broken_char = await rigged_character(db, user.id, storage=storage)
    await CharacterRepository(db).update(broken_char, rigged_model_url=None)
    await db.commit()
    balance_before = await wallet_balance(db, user.id)
    broken_animation = await service.create_for_user(
        user.id, animation_draft(broken_char.id)
    )
    failed_animation = await service.dispatch_generation(broken_animation.id)
    assert failed_animation is not None
    assert failed_animation.status is GenerationStatus.FAILED
    assert await wallet_balance(db, user.id) == balance_before - 25

    # Legacy character with only public URLs resolves storage keys from URLs.
    legacy = await CharacterRepository(db).create(
        Character(
            id=uuid7(),
            user_id=user.id,
            name="Legacy",
            model_url="https://cdn.example/generations/char/rigged.glb",
            rigged_model_url="https://cdn.example/generations/char/rigged.glb",
            rig_fbx_url="https://cdn.example/generations/char/rigged.fbx",
            is_rigged=True,
        )
    )
    await db.commit()
    legacy_animation = await service.create_for_user(
        user.id, animation_draft(legacy.id)
    )
    dispatched = await service.dispatch_generation(legacy_animation.id)
    assert dispatched is not None
    assert dispatched.status is GenerationStatus.QUEUED


async def test_character_result_upload_completes_and_is_idempotent(
    db: DatabaseManager,
) -> None:
    service, provider, _buffer, storage = make_service(db)
    user = await create_user(db, credits=1000)
    generation = await service.create_for_user(user.id, character_draft())
    await service.dispatch_generation(generation.id)
    token = str(provider.submitted[0][1]["result_upload_token"])
    assert service.verify_result_token(generation.id, token) is True
    assert service.verify_result_token(generation.id, "bad") is False

    files = {
        "static_glb": GLB,
        "preview_png": PNG,
        "rigged_glb": GLB,
        "rigged_fbx": FBX,
        "model_glb": GLB,
        "metadata_json": b'{"duration_ms": 1200, "clips": ["idle"]}',
    }
    meta = {
        "rig": {"ok": True, "seed": 7, "error": None},
        "clips": ["idle"],
        "duration_ms": 1200,
        "metadata": {"duration_ms": 1200, "clips": ["idle"]},
    }
    completed = await service.complete_result_upload(
        generation.id, token, upload(files=files, meta=meta)
    )
    assert completed.status is GenerationStatus.COMPLETED
    assert completed.character_id is not None
    assert completed.result is not None
    assert "base64" not in str(completed.result)
    character = await CharacterRepository(db).get_by_id(completed.character_id)
    assert character is not None
    assert character.is_rigged is True
    assert character.model_url == (
        f"https://cdn.example/generations/{generation.id}/model.glb"
    )
    assert character.preview_url == (
        f"https://cdn.example/generations/{generation.id}/preview.png"
    )
    assert character.rigged_model_url == (
        f"https://cdn.example/generations/{generation.id}/rigged.glb"
    )
    assert character.rig_fbx_url == (
        f"https://cdn.example/generations/{generation.id}/rigged.fbx"
    )
    assert character.asset_meta is not None
    assert character.asset_meta["provider"] == "hunyuan"
    assert character.asset_meta["model_key"] == (
        f"generations/{generation.id}/model.glb"
    )
    assert character.asset_meta["rigged_model_key"] == (
        f"generations/{generation.id}/rigged.glb"
    )
    assert character.asset_meta["rig_fbx_key"] == (
        f"generations/{generation.id}/rigged.fbx"
    )
    assert storage.content_types[f"generations/{generation.id}/model.glb"] == (
        "model/gltf-binary"
    )
    assert storage.content_types[f"generations/{generation.id}/preview.png"] == (
        "image/png"
    )
    assert storage.content_types[f"generations/{generation.id}/rigged.fbx"] == (
        "application/octet-stream"
    )

    again = await service.complete_result_upload(
        generation.id, token, upload(files={"model_glb": GLB}, meta={})
    )
    assert again.status is GenerationStatus.COMPLETED
    count = await db.scalar(select(func.count()).select_from(CharacterModel))
    assert count == 1

    with pytest.raises(UnauthorizedError):
        await service.complete_result_upload(
            generation.id, "wrong", upload(files={"model_glb": GLB})
        )
    missing_id = uuid7()
    missing_signer = service.completion.result_signer
    assert missing_signer is not None
    with pytest.raises(NotFoundError):
        await service.complete_result_upload(
            missing_id,
            missing_signer.create_token(missing_id),
            upload(files={"model_glb": GLB}),
        )


async def test_result_upload_validation_and_storage_failures(
    db: DatabaseManager,
) -> None:
    service, provider, _buffer, storage = make_service(db)
    user = await create_user(db, credits=1000)
    generation = await service.create_for_user(user.id, character_draft())
    await service.dispatch_generation(generation.id)
    token = str(provider.submitted[0][1]["result_upload_token"])

    invalid_uploads = [
        upload(files={"unknown": GLB}),
        upload(files={"preview_png": PNG}),
        upload(files={"model_glb": b"not-glb"}),
        upload(files={"model_glb": b""}),
        upload(files={"model_glb": GLB, "rigged_fbx": b"bad"}),
        upload(files={"model_glb": GLB, "preview_png": b"bad"}),
        upload(files={"model_glb": GLB, "metadata_json": b"[]"}),
    ]
    for bad in invalid_uploads:
        with pytest.raises(ValidationError):
            await service.complete_result_upload(generation.id, token, bad)

    service.completion.runtime_policy = dataclasses.replace(
        service.completion.runtime_policy, max_result_file_bytes=4
    )
    with pytest.raises(ValidationError, match="too large"):
        await service.complete_result_upload(
            generation.id, token, upload(files={"model_glb": GLB})
        )
    service.completion.runtime_policy = dataclasses.replace(
        service.completion.runtime_policy, max_result_file_bytes=1000
    )
    service.completion.runtime_policy = dataclasses.replace(
        service.completion.runtime_policy, max_result_total_bytes=4
    )
    with pytest.raises(ValidationError, match="too large"):
        await service.complete_result_upload(
            generation.id, token, upload(files={"model_glb": GLB})
        )
    service.completion.runtime_policy = dataclasses.replace(
        service.completion.runtime_policy, max_result_total_bytes=1000
    )

    storage.fail_put = True
    with pytest.raises(StorageError):
        await service.complete_result_upload(
            generation.id, token, upload(files={"model_glb": GLB}, meta={})
        )
    assert f"generations/{generation.id}/" in storage.deleted_prefixes
    storage.fail_put = False
    assert (
        await GenerationRepository(db).find_by_id(generation.id)
    ).status is GenerationStatus.QUEUED  # type: ignore[union-attr]

    # A character result without rigging still completes with static model.
    static = await service.complete_result_upload(
        generation.id,
        token,
        upload(
            files={"static_glb": GLB},
            meta={"rig": {"ok": False, "seed": 7, "error": "bad"}},
        ),
    )
    assert static.status is GenerationStatus.COMPLETED
    character = (
        await CharacterRepository(db).get_by_id(static.character_id)  # type: ignore[arg-type]
    )
    assert character is not None
    assert character.is_rigged is False
    assert character.rigged_model_url is None


async def test_animation_result_upload_updates_character_and_creates_animation(
    db: DatabaseManager,
) -> None:
    service, provider, _buffer, storage = make_service(db)
    user = await create_user(db, credits=1000)
    character = await rigged_character(db, user.id, storage=storage)
    await db.commit()
    generation = await service.create_for_user(
        user.id, animation_draft(character.id, clip_name="dance", is_loop=True)
    )
    await service.dispatch_generation(generation.id)
    token = str(provider.submitted[-1][1]["result_upload_token"])
    completed = await service.complete_result_upload(
        generation.id,
        token,
        upload(
            files={
                "model_glb": GLB,
                "clip_glb": GLB,
                "metadata_json": b'{"duration_ms": 2500, "clips": ["idle", "dance"]}',
            },
            meta={
                "duration_ms": 2500,
                "clips": ["idle", "dance"],
                "metadata": {"duration_ms": 2500, "clips": ["idle", "dance"]},
            },
        ),
    )
    assert completed.status is GenerationStatus.COMPLETED
    assert completed.animation_id is not None
    animation = await AnimationRepository(db).get_by_id(completed.animation_id)
    assert animation is not None
    assert animation.file_url == (
        f"https://cdn.example/generations/{generation.id}/clip.glb"
    )
    assert animation.clip_name == "dance"
    assert animation.is_loop is True
    assert animation.duration_ms == 2500
    assert animation.asset_meta is not None
    assert animation.asset_meta["merged_model_key"] == (
        f"generations/{generation.id}/model.glb"
    )
    updated_character = await CharacterRepository(db).get_by_id(character.id)
    assert updated_character is not None
    assert updated_character.model_url == (
        f"https://cdn.example/generations/{generation.id}/model.glb"
    )
    assert updated_character.asset_meta is not None
    assert updated_character.asset_meta["model_key"] == (
        f"generations/{generation.id}/model.glb"
    )
    assert updated_character.asset_meta["clips"] == ["idle", "dance"]
    assert updated_character.asset_meta["rigged_model_key"] == (
        "generations/char/rigged.glb"
    )

    # Character fallback selects rigged/static and clip-only animation fallback.
    char_generation = await service.create_for_user(user.id, character_draft())
    await service.dispatch_generation(char_generation.id)
    char_token = str(provider.submitted[-1][1]["result_upload_token"])
    static_done = await service.complete_result_upload(
        char_generation.id,
        char_token,
        upload(files={"static_glb": GLB, "model_glb": GLB, "metadata_json": b"{}"}),
    )
    assert static_done.status is GenerationStatus.COMPLETED

    anim2 = await service.create_for_user(
        user.id, animation_draft(character.id, clip_name="wave")
    )
    await service.dispatch_generation(anim2.id)
    anim_token = str(provider.submitted[-1][1]["result_upload_token"])
    only_model = await service.complete_result_upload(
        anim2.id, anim_token, upload(files={"model_glb": GLB})
    )
    assert only_model.status is GenerationStatus.COMPLETED
    anim_record = (
        await AnimationRepository(db).get_by_id(only_model.animation_id)  # type: ignore[arg-type]
    )
    assert anim_record is not None
    assert anim_record.file_url.endswith("/model.glb")

    # Deleted character fails animation completion and cleans up artifacts.
    anim3 = await service.create_for_user(
        user.id, animation_draft(character.id, clip_name="jump")
    )
    await service.dispatch_generation(anim3.id)
    anim3_token = str(provider.submitted[-1][1]["result_upload_token"])
    await CharacterRepository(db).delete(character.id)
    await db.commit()
    storage.deleted_prefixes.clear()
    with pytest.raises(ValidationError, match="no character"):
        await service.complete_result_upload(
            anim3.id, anim3_token, upload(files={"model_glb": GLB})
        )
    failed = await GenerationRepository(db).find_by_id(anim3.id)
    assert failed is not None
    assert failed.status is GenerationStatus.FAILED
    assert f"generations/{anim3.id}/" in storage.deleted_prefixes


async def test_network_failure_cleanup_and_bad_upload_branch(
    db: DatabaseManager, monkeypatch
) -> None:
    service, provider, _buffer, storage = make_service(db)
    user = await create_user(db, credits=1000)
    generation = await service.create_for_user(user.id, character_draft())
    await service.dispatch_generation(generation.id)
    token = str(provider.submitted[0][1]["result_upload_token"])

    storage.fail_delete = True
    storage.fail_put = True
    with pytest.raises(StorageError):
        await service.complete_result_upload(
            generation.id, token, upload(files={"model_glb": GLB})
        )
    storage.fail_put = False
    storage.fail_delete = False

    # Force the finish update to report no matching active row.
    async def finish_false(*args, **kwargs):
        del args, kwargs
        return False

    monkeypatch.setattr(service.repository, "finish", finish_false)
    result = await service.completion._persist_uploaded_result(
        generation.id,
        GenerationType.CHARACTER,
        {
            "model_glb": StoredObject(
                key=f"generations/{generation.id}/model.glb",
                public_url="https://cdn.example/model.glb",
            )
        },
        {"rig": {"ok": True}},
    )
    assert result is not None
    assert result.status is GenerationStatus.QUEUED


async def test_legacy_provider_status_updates_and_completion(
    db: DatabaseManager,
) -> None:
    service, _provider, _buffer, _storage = make_service(db)
    user = await create_user(db, credits=2000)
    generation = await service.create_for_user(user.id, character_draft())
    await service.dispatch_generation(generation.id)
    assert (
        await service.sync_provider_status(
            UUID(int=0), ProviderJobStatus("x", "in_queue")
        )
        is None
    )

    unknown = await service.sync_provider_status(
        generation.id, ProviderJobStatus("job-1", "mystery")
    )
    assert unknown is not None
    assert unknown.status is GenerationStatus.QUEUED

    queued = await service.sync_provider_status(
        generation.id, ProviderJobStatus("job-1", "in_queue")
    )
    assert queued is not None
    assert queued.stage == "queued_on_gpu"

    processing = await service.sync_provider_status(
        generation.id,
        ProviderJobStatus("job-1", "in_progress", progress=55),
    )
    assert processing is not None
    assert processing.status is GenerationStatus.PROCESSING
    assert processing.stage == "processing"
    assert processing.progress == 55
    processing_no_progress = await service.sync_provider_status(
        generation.id,
        ProviderJobStatus("job-1", "in_progress", progress=None),
    )
    assert processing_no_progress is not None
    assert processing_no_progress.progress == 55

    completed = await service.sync_provider_status(
        generation.id,
        ProviderJobStatus(
            "job-1",
            "completed",
            output={
                "static_glb_url": "https://cdn.example/static.glb",
                "rigged_glb_url": "https://cdn.example/rigged.glb",
                "rigged_fbx_url": "https://cdn.example/rigged.fbx",
                "model_glb_url": "https://cdn.example/model.glb",
                "preview_url": "https://cdn.example/preview.png",
                "duration_ms": 3200,
                "clips": ["idle"],
                "rig": {"ok": True, "seed": 7, "error": None},
            },
        ),
    )
    assert completed is not None
    assert completed.status is GenerationStatus.COMPLETED
    assert completed.character_id is not None
    assert completed.duration_ms == 3200
    assert completed.result is not None
    character = await CharacterRepository(db).get_by_id(completed.character_id)
    assert character is not None
    assert character.is_rigged is True
    assert character.rigged_model_url == "https://cdn.example/rigged.glb"
    assert character.rig_fbx_url == "https://cdn.example/rigged.fbx"
    assert character.model_url == "https://cdn.example/model.glb"
    assert character.asset_meta is not None
    assert character.asset_meta["provider"] == "hunyuan"
    await service.sync_provider_status(
        generation.id,
        ProviderJobStatus("job-1", "completed", output={}),
    )
    assert await service.sync_job("missing-job") is None


async def test_legacy_completion_failures_animation_and_failure_statuses(
    db: DatabaseManager,
) -> None:
    service, _provider, _buffer, storage = make_service(db)
    user = await create_user(db, credits=2000)
    rigged = await rigged_character(db, user.id, storage=storage)

    static_generation = await service.create_for_user(user.id, character_draft())
    await service.dispatch_generation(static_generation.id)
    static_done = await service.sync_provider_status(
        static_generation.id,
        ProviderJobStatus(
            "job-1",
            "completed",
            output={
                "static_glb_url": "https://cdn.example/static.glb",
                "rig": {"ok": False, "error": "missing hands"},
            },
        ),
    )
    assert static_done is not None
    assert static_done.character_id is not None
    static_character = await CharacterRepository(db).get_by_id(static_done.character_id)
    assert static_character is not None
    assert static_character.is_rigged is False
    assert static_character.model_url == "https://cdn.example/static.glb"

    animation = await service.create_for_user(
        user.id, animation_draft(rigged.id, clip_name="dance", is_loop=True)
    )
    await service.dispatch_generation(animation.id)
    provider = service.status_sync.generation_provider
    assert isinstance(provider, FakeGenerationProvider)
    provider.status_results.append(
        ProviderJobStatus(
            "job-2",
            "completed",
            output={
                "model_glb_url": "https://cdn.example/merged.glb",
                "clip_glb_url": "https://cdn.example/clip.glb",
                "metadata": {"duration_ms": 2500, "clips": ["idle", "dance"]},
            },
        )
    )
    synced = await service.sync_job("job-2")
    assert synced is not None
    assert synced.status is GenerationStatus.COMPLETED
    assert synced.animation_id is not None
    assert synced.duration_ms == 2500
    updated_character = await CharacterRepository(db).get_by_id(rigged.id)
    assert updated_character is not None
    assert updated_character.model_url == "https://cdn.example/merged.glb"
    stored_animation = await AnimationRepository(db).get_by_id(synced.animation_id)
    assert stored_animation is not None
    assert stored_animation.clip_name == "dance"
    assert stored_animation.is_loop is True
    assert stored_animation.duration_ms == 2500
    assert stored_animation.file_url == "https://cdn.example/clip.glb"

    balance_before = await wallet_balance(db, user.id)
    broken_result = await service.create_for_user(user.id, animation_draft(rigged.id))
    await service.dispatch_generation(broken_result.id)
    failed = await service.sync_provider_status(
        broken_result.id,
        ProviderJobStatus("job-3", "completed", output={}),
    )
    assert failed is not None
    assert failed.status is GenerationStatus.FAILED
    assert await wallet_balance(db, user.id) == balance_before - 25

    no_url = await service.create_for_user(user.id, character_draft())
    await service.dispatch_generation(no_url.id)
    failed_char = await service.sync_provider_status(
        no_url.id,
        ProviderJobStatus("job-4", "completed", output={}),
    )
    assert failed_char is not None
    assert failed_char.status is GenerationStatus.FAILED

    orphan_character = await rigged_character(db, user.id, storage=storage)
    orphan_generation = await service.create_for_user(
        user.id, animation_draft(orphan_character.id)
    )
    await service.dispatch_generation(orphan_generation.id)
    await CharacterRepository(db).delete(orphan_character.id)
    await db.commit()
    orphan_failed = await service.sync_provider_status(
        orphan_generation.id,
        ProviderJobStatus(
            "job-5",
            "completed",
            output={
                "model_glb_url": "https://cdn.example/m.glb",
                "clip_glb_url": "https://cdn.example/c.glb",
            },
        ),
    )
    assert orphan_failed is not None
    assert orphan_failed.status is GenerationStatus.FAILED

    for remote_status, expected in (
        ("failed", GenerationStatus.FAILED),
        ("timed_out", GenerationStatus.TIMED_OUT),
        ("cancelled", GenerationStatus.CANCELLED),
    ):
        balance_before = await wallet_balance(db, user.id)
        pending = await service.create_for_user(user.id, character_draft())
        await service.dispatch_generation(pending.id)
        result = await service.sync_provider_status(
            pending.id,
            ProviderJobStatus("job-x", remote_status, error=None),
        )
        assert result is not None
        assert result.status is expected
        assert result.error is not None
        assert await wallet_balance(db, user.id) == balance_before - 40

    assert await service.fail_generation(UUID(int=0), "missing") is None
    assert (
        await service.fail_generation(generation_id=static_generation.id, error="again")
        is not None
    )


async def test_fail_zero_credit_generation_and_stale_expiry(
    db: DatabaseManager,
) -> None:
    service, _provider, buffer, _storage = make_service(db)
    user = await create_user(db, credits=100)
    zero = await GenerationRepository(db).create(
        Generation(
            id=uuid7(),
            user_id=user.id,
            type=GenerationType.CHARACTER,
            status=GenerationStatus.PENDING,
            prompt="Legacy",
            credits_spent=0,
        )
    )
    await db.commit()
    failed = await service.fail_generation(zero.id, "boom")
    assert failed is not None
    assert failed.status is GenerationStatus.FAILED
    assert await wallet_balance(db, user.id) == 100

    now = datetime.now(UTC)
    repository = GenerationRepository(db)
    stale_pending = await repository.create(
        Generation(
            id=uuid7(),
            user_id=user.id,
            type=GenerationType.CHARACTER,
            status=GenerationStatus.PENDING,
            prompt="Old pending",
            provider="hunyuan",
            credits_spent=40,
            created_at=now - timedelta(hours=1),
        )
    )
    stale_queued = await repository.create(
        Generation(
            id=uuid7(),
            user_id=user.id,
            type=GenerationType.CHARACTER,
            status=GenerationStatus.QUEUED,
            prompt="Orphaned queued",
            provider="hunyuan",
            credits_spent=40,
            created_at=now - timedelta(hours=1),
        )
    )
    fresh = await service.create_for_user(user.id, character_draft())
    buffer.items[stale_pending.id] = character_draft().input_image  # type: ignore[index]
    await db.commit()

    cutoff = now - timedelta(minutes=30)
    assert await service.expire_stale_generations(cutoff) == 2
    expired_pending = await repository.find_by_id(stale_pending.id)
    expired_queued = await repository.find_by_id(stale_queued.id)
    still_pending = await repository.find_by_id(fresh.id)
    assert expired_pending is not None
    assert expired_pending.status is GenerationStatus.TIMED_OUT
    assert expired_queued is not None
    assert expired_queued.status is GenerationStatus.TIMED_OUT
    assert still_pending is not None
    assert still_pending.status is GenerationStatus.PENDING
    assert stale_pending.id not in buffer.items
    assert await service.expire_stale_generations(cutoff) == 0
    assert await wallet_balance(db, user.id) == 60


async def test_database_rejects_legacy_hy3d36_provider_and_duplicate_idempotency(
    db: DatabaseManager,
) -> None:
    service, _provider, _buffer, _storage = make_service(db)
    user = await create_user(db, credits=1000)
    generation = await service.create_character_for_user(
        user.id, character_draft(), idempotency_key="unique-key"
    )
    await db.commit()

    statement = (
        update(GenerationModel)
        .where(GenerationModel.id == generation.id)
        .values(provider="hy3d36")
    )
    with pytest.raises(IntegrityError):
        await db.execute(statement)
    await db.rollback()

    duplicate = Generation(
        id=uuid7(),
        user_id=user.id,
        type=GenerationType.CHARACTER,
        status=GenerationStatus.PENDING,
        prompt="Duplicate",
        provider="hunyuan",
        credits_spent=40,
        idempotency_key="unique-key",
    )
    with pytest.raises(DuplicateIdempotencyKeyError):
        await GenerationRepository(db).create(duplicate)
    await db.rollback()


def test_artifact_validators_cover_all_signatures() -> None:
    validate_artifact_bytes("model_glb", GLB)
    validate_artifact_bytes("preview_png", PNG)
    validate_artifact_bytes("preview_png", b"\xff\xd8\xffjpeg")
    validate_artifact_bytes("preview_png", b"RIFF\x00\x00\x00\x00WEBP")
    validate_artifact_bytes("rigged_fbx", FBX)
    validate_artifact_bytes("rigged_fbx", b"; FBX ASCII")
    validate_artifact_bytes("metadata_json", b"{}")
    for name, data in (
        ("preview_png", b"not-image"),
        ("model_glb", b"not-glb"),
        ("rigged_fbx", b"bad"),
        ("metadata_json", b"not-json"),
        ("unknown", b"x"),
        ("model_glb", b""),
    ):
        with pytest.raises(ValidationError):
            validate_artifact_bytes(name, data)
