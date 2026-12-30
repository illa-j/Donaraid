from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid7

import pytest
from sqlalchemy import func, select

from adapters.database import DatabaseManager
from adapters.database.models import CharacterModel
from adapters.database.repositories import (
    AnimationRepository,
    CharacterRepository,
    GenerationRepository,
    UserRepository,
    WalletRepository,
)
from adapters.settings import GenerationSettings
from domain.entities import (
    Character,
    Generation,
    GenerationDraft,
    User,
    Wallet,
)
from domain.enums import GenerationStatus, GenerationType
from domain.exceptions import (
    ConflictError,
    GenerationProviderError,
    InsufficientBalanceError,
    NotFoundError,
    ValidationError,
)
from domain.services.generation_pipeline import GenerationPipelineService
from ports.services import (
    CharacterModelProviderInterface,
    CharacterSourceAssets,
    GenerationProviderInterface,
    ProviderJobStatus,
)


class FakeGenerationProvider(GenerationProviderInterface):
    def __init__(self) -> None:
        self.submitted: list[tuple[str, dict[str, object]]] = []
        self.submit_error: Exception | None = None
        self.status_error: Exception | None = None
        self.status_results: list[ProviderJobStatus] = []
        self.cancel_result = True
        self.cancelled: list[str] = []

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

    async def cancel(self, job_id: str) -> bool:
        self.cancelled.append(job_id)
        return self.cancel_result


class FakeCharacterProvider(CharacterModelProviderInterface):
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []
        self.error: Exception | None = None
        self.assets = CharacterSourceAssets(
            static_glb_url="https://cdn.example/static.glb",
            preview_url="https://cdn.example/preview.png",
            metadata={"faces": 48000},
        )

    async def generate(
        self, *, prompt: str, image_url: str, seed: int
    ) -> CharacterSourceAssets:
        if self.error is not None:
            raise self.error
        self.calls.append({"prompt": prompt, "image_url": image_url, "seed": seed})
        return self.assets


def make_config(**overrides: object) -> GenerationSettings:
    defaults: dict[str, object] = {
        "CHARACTER_HUNYUAN_COST_CREDITS": 40,
        "CHARACTER_HY3D36_COST_CREDITS": 600,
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
    character_provider: FakeCharacterProvider | None = None,
    config: GenerationSettings | None = None,
) -> tuple[GenerationPipelineService, FakeGenerationProvider, FakeCharacterProvider]:
    generation_provider = provider or FakeGenerationProvider()
    model_provider = character_provider or FakeCharacterProvider()
    service = GenerationPipelineService(
        GenerationRepository(db),
        CharacterRepository(db),
        AnimationRepository(db),
        WalletRepository(db),
        generation_provider,
        model_provider,
        db,
        policy=(config or make_config()).policy(),
    )
    return service, generation_provider, model_provider


async def wallet_balance(db: DatabaseManager, user_id: UUID) -> int:
    wallet = await WalletRepository(db).get_by_user_id(user_id)
    assert wallet is not None
    return wallet.balance


async def rigged_character(
    db: DatabaseManager,
    user_id: UUID,
    *,
    is_rigged: bool = True,
) -> Character:
    return await CharacterRepository(db).create(
        Character(
            id=uuid7(),
            user_id=user_id,
            name="Rigged",
            model_url="https://cdn.example/model.glb",
            rigged_model_url=("https://cdn.example/rigged.glb" if is_rigged else None),
            rig_fbx_url="https://cdn.example/rigged.fbx" if is_rigged else None,
            is_rigged=is_rigged,
        )
    )


def character_draft(**overrides: object) -> GenerationDraft:
    data: dict[str, object] = {
        "type": GenerationType.CHARACTER,
        "provider": "hunyuan",
        "prompt": "A mint moon robot",
        "input_image_url": "https://cdn.example/ref.png",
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


async def test_create_character_generation_validation_and_debit(
    db: DatabaseManager,
) -> None:
    service, _, _ = make_service(db, config=make_config(MAX_PROMPT_LENGTH=20))
    options = service.options()
    assert len(options["character_providers"]) == 2  # type: ignore[arg-type]
    user = await create_user(db, credits=0)

    with pytest.raises(InsufficientBalanceError) as exc:
        await service.create_for_user(user.id, character_draft())
    assert "Not enough credits" in exc.value.message
    assert await wallet_balance(db, user.id) == 0
    assert await GenerationRepository(db).list_by_user(user.id) == []

    invalid_drafts = [
        character_draft(prompt=""),
        character_draft(prompt="x" * 21),
        character_draft(provider="bad"),
        character_draft(input_image_url=None),
        character_draft(input_image_url="ftp://bad/ref.png"),
        character_draft(clip_name="wave"),
    ]
    for draft in invalid_drafts:
        with pytest.raises(ValidationError):
            await service.create_for_user(user.id, draft)

    await WalletRepository(db).credit(user.id, 100, description="Top up")
    await db.commit()
    created = await service.create_for_user(user.id, character_draft())
    assert created.type is GenerationType.CHARACTER
    assert created.status is GenerationStatus.PENDING
    assert created.provider == "hunyuan"
    assert created.credits_spent == 40
    assert created.progress == 0
    assert created.seed is not None
    assert await wallet_balance(db, user.id) == 60
    transactions = await WalletRepository(db).get_by_user_id(user.id)
    assert transactions is not None


async def test_create_animation_generation_validation_and_success(
    db: DatabaseManager,
) -> None:
    service, _, _ = make_service(db)
    user = await create_user(db, credits=100)
    other = await create_user(db, credits=100)
    unrigged = await rigged_character(db, user.id, is_rigged=False)
    foreign = await rigged_character(db, other.id)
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
    rigged = await rigged_character(db, user.id)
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


async def test_retry_generation_copies_draft_and_charges_again(
    db: DatabaseManager,
) -> None:
    service, provider, _ = make_service(db)
    user = await create_user(db, credits=100)
    other = await create_user(db, credits=100)

    generation = await service.create_for_user(user.id, character_draft())
    assert await wallet_balance(db, user.id) == 60
    failed = await service.fail_generation(generation.id, "failed")
    assert failed is not None
    assert failed.status is GenerationStatus.FAILED
    # Credits are not refunded on failure or retry.
    assert await wallet_balance(db, user.id) == 60
    with pytest.raises(NotFoundError):
        await service.retry_for_user(other.id, generation.id)

    retried = await service.retry_for_user(user.id, generation.id)
    assert retried.status is GenerationStatus.PENDING
    assert retried.id != generation.id
    assert retried.prompt == generation.prompt
    assert retried.provider == "hunyuan"
    assert await wallet_balance(db, user.id) == 20
    with pytest.raises(ConflictError):
        await service.retry_for_user(user.id, retried.id)
    with pytest.raises(NotFoundError):
        await service.retry_for_user(other.id, generation.id)
    assert provider.cancelled == []

    await WalletRepository(db).credit(user.id, 100, description="Top up")
    await db.commit()
    animation = await service.create_for_user(
        user.id,
        animation_draft((await rigged_character(db, user.id)).id),
    )
    await service.fail_generation(animation.id, "failed")
    animation_retry = await service.retry_for_user(user.id, animation.id)
    assert animation_retry.type is GenerationType.ANIMATION
    assert animation_retry.clip_name == "wave_hello"
    assert animation_retry.duration_seconds == 3
    assert animation_retry.is_loop is False
    assert animation_retry.character_id == animation.character_id


async def test_dispatch_tasks_and_failures(db: DatabaseManager) -> None:
    service, provider, character_provider = make_service(db)
    user = await create_user(db, credits=2000)

    hunyuan = await service.create_for_user(user.id, character_draft())
    dispatched = await service.dispatch_generation(hunyuan.id)
    assert dispatched is not None
    assert dispatched.status is GenerationStatus.QUEUED
    assert dispatched.runpod_job_id == "job-1"
    assert dispatched.runpod_endpoint_id == "ep-1"
    assert dispatched.stage == "submitted"
    task, payload = provider.submitted[0]
    assert task == "character_generate"
    assert payload["image_url"] == "https://cdn.example/ref.png"
    assert payload["generate_rig"] is True
    assert isinstance(payload["idle"], dict)
    # Dispatching a non-pending generation returns it unchanged.
    again = await service.dispatch_generation(hunyuan.id)
    assert again is not None
    assert again.runpod_job_id == "job-1"
    assert len(provider.submitted) == 1

    rigged = await rigged_character(db, user.id)
    animation = await service.create_for_user(
        user.id, animation_draft(rigged.id, duration_seconds=4, is_loop=True)
    )
    dispatched_animation = await service.dispatch_generation(animation.id)
    assert dispatched_animation is not None
    task, payload = provider.submitted[1]
    assert task == "animation_generate"
    assert payload["character_glb_url"] == "https://cdn.example/rigged.glb"
    assert payload["character_fbx_url"] == "https://cdn.example/rigged.fbx"
    assert payload["duration"] == 4
    assert payload["clip_name"] == "wave_hello"
    assert payload["loop"] is True

    # Hy3D provider path calls the model API and submits character_finish.
    hy3d = await service.create_for_user(user.id, character_draft(provider="hy3d36"))
    dispatched_hy3d = await service.dispatch_generation(hy3d.id)
    assert dispatched_hy3d is not None
    assert dispatched_hy3d.status is GenerationStatus.QUEUED
    assert character_provider.calls[0]["prompt"] == "A mint moon robot"
    task, payload = provider.submitted[2]
    assert task == "character_finish"
    assert payload["static_glb_url"] == "https://cdn.example/static.glb"
    assert payload["preview_url"] == "https://cdn.example/preview.png"
    assert payload["source_metadata"] == {"faces": 48000}

    # Hy3D API failure fails the generation without refunding credits.
    balance_before = await wallet_balance(db, user.id)
    character_provider.error = GenerationProviderError("api down")
    hy3d_bad = await service.create_for_user(
        user.id, character_draft(provider="hy3d36")
    )
    failed_hy3d = await service.dispatch_generation(hy3d_bad.id)
    assert failed_hy3d is not None
    assert failed_hy3d.status is GenerationStatus.FAILED
    assert failed_hy3d.error == "api down"
    assert await wallet_balance(db, user.id) == balance_before - 600

    # RunPod submit failure also fails without refund.
    character_provider.error = None
    balance_before = await wallet_balance(db, user.id)
    provider.submit_error = GenerationProviderError("runpod down")
    submit_fail = await service.create_for_user(user.id, character_draft())
    failed_submit = await service.dispatch_generation(submit_fail.id)
    assert failed_submit is not None
    assert failed_submit.status is GenerationStatus.FAILED
    assert await wallet_balance(db, user.id) == balance_before - 40
    provider.submit_error = None

    # Missing rig URLs on the character fails animation dispatch.
    broken = await rigged_character(db, user.id)
    balance_before = await wallet_balance(db, user.id)
    broken_animation = await service.create_for_user(
        user.id, animation_draft(broken.id)
    )
    await CharacterRepository(db).update(broken, rigged_model_url=None)
    await db.commit()
    failed_animation = await service.dispatch_generation(broken_animation.id)
    assert failed_animation is not None
    assert failed_animation.status is GenerationStatus.FAILED
    assert await wallet_balance(db, user.id) == balance_before - 25

    # Lost claim race leaves the generation untouched.
    pending = await service.create_for_user(user.id, character_draft())

    async def no_claim(_generation_id: UUID) -> bool:
        return False

    service.repository.claim_for_submit = no_claim  # type: ignore[method-assign]
    race = await service.dispatch_generation(pending.id)
    assert race is not None
    assert race.status is GenerationStatus.PENDING
    assert await service.dispatch_generation(UUID(int=0)) is None


async def test_provider_status_updates_and_completion(db: DatabaseManager) -> None:
    service, _provider, _ = make_service(db)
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
    # Idempotent status sync does not create another character.
    await service.sync_provider_status(
        generation.id,
        ProviderJobStatus("job-1", "completed", output={}),
    )
    assert await service.sync_job("missing-job") is None


async def test_completion_failures_and_animation_result(db: DatabaseManager) -> None:
    service, provider, _ = make_service(db)
    user = await create_user(db, credits=2000)
    rigged = await rigged_character(db, user.id)

    # Character completion with failed rig keeps static model and is_rigged false.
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

    # Animation completion creates animation and updates character model_url.
    animation = await service.create_for_user(
        user.id, animation_draft(rigged.id, clip_name="dance", is_loop=True)
    )
    await service.dispatch_generation(animation.id)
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

    # Animation completed with missing URLs fails without refund.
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

    # Character completed with no GLB URL fails.
    no_url = await service.create_for_user(user.id, character_draft())
    await service.dispatch_generation(no_url.id)
    failed_char = await service.sync_provider_status(
        no_url.id,
        ProviderJobStatus("job-4", "completed", output={}),
    )
    assert failed_char is not None
    assert failed_char.status is GenerationStatus.FAILED

    # Animation whose target character was deleted fails.
    orphan_character = await rigged_character(db, user.id)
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

    # Provider failure statuses map to terminal statuses without refund.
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

    # Failing unknown/terminal generations is idempotent.
    assert await service.fail_generation(UUID(int=0), "missing") is None
    assert (
        await service.fail_generation(generation_id=static_generation.id, error="again")
        is not None
    )


async def test_fail_zero_credit_generation_does_not_touch_wallet(
    db: DatabaseManager,
) -> None:
    service, _, _ = make_service(db)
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
    count = await db.scalar(
        select(func.count())
        .select_from(CharacterModel)
        .where(CharacterModel.user_id == user.id)
    )
    assert count == 0


async def test_expire_stale_generations_times_out_old_active_jobs(
    db: DatabaseManager,
) -> None:
    service, _, _ = make_service(db)
    user = await create_user(db, credits=100)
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
            provider="hy3d36",
            credits_spent=600,
            created_at=now - timedelta(hours=1),
        )
    )
    fresh = await service.create_for_user(user.id, character_draft())
    await db.commit()

    cutoff = now - timedelta(minutes=30)
    assert await service.expire_stale_generations(cutoff) == 2
    expired_pending = await repository.find_by_id(stale_pending.id)
    expired_queued = await repository.find_by_id(stale_queued.id)
    still_pending = await repository.find_by_id(fresh.id)
    assert expired_pending is not None
    assert expired_pending.status is GenerationStatus.TIMED_OUT
    assert expired_pending.error == "Generation timed out"
    assert expired_queued is not None
    assert expired_queued.status is GenerationStatus.TIMED_OUT
    assert still_pending is not None
    assert still_pending.status is GenerationStatus.PENDING
    assert await service.expire_stale_generations(cutoff) == 0
    # Timeout does not return credits.
    assert await wallet_balance(db, user.id) == 60
