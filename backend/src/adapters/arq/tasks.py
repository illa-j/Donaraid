import logging
from collections.abc import Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
from datetime import UTC, datetime, timedelta
from uuid import UUID

from adapters.database import DatabaseManager, session_scope
from adapters.database.repositories import (
    AdminRefreshTokenRepository,
    AnimationRepository,
    CharacterRepository,
    GenerationRepository,
    LiveEventRepository,
    OverlayActionRepository,
    PaymentRepository,
    UserRefreshTokenRepository,
    UserRepository,
    WalletRepository,
)
from adapters.payments import TelegramStarsPayments
from adapters.redis import RedisGenerationInputBuffer, RedisPaymentRetryQueue
from adapters.runpod import RunPodGenerationProvider
from adapters.settings import settings
from adapters.storage import S3ObjectStorage
from domain.enums import GenerationStatus
from domain.security import ResultUploadTokenSigner
from domain.services import MaintenanceService, PaymentService
from domain.services.generation_pipeline import GenerationPipelineService
from domain.services.payment_recovery import (
    PaymentReconciliationService,
    PaymentRetryService,
)
from ports.services import (
    GenerationInputBufferInterface,
    GenerationProviderInterface,
    GenerationResultSignerInterface,
    ObjectStorageInterface,
    PaymentProviderInterface,
    PaymentServiceInterface,
)

logger = logging.getLogger(__name__)


def build_generation_pipeline_service(
    db: DatabaseManager,
    generation_provider: GenerationProviderInterface,
    *,
    input_buffer: GenerationInputBufferInterface | None = None,
    storage: ObjectStorageInterface | None = None,
    result_signer: GenerationResultSignerInterface | None = None,
) -> GenerationPipelineService:
    generation_settings = settings.GENERATION_SETTINGS
    return GenerationPipelineService(
        GenerationRepository(db),
        CharacterRepository(db),
        AnimationRepository(db),
        WalletRepository(db),
        generation_provider,
        db,
        policy=generation_settings.policy(),
        input_buffer=input_buffer,
        storage=storage,
        result_signer=result_signer,
        runtime_policy=generation_settings.runtime_policy(),
    )


def build_maintenance_service(db: DatabaseManager) -> MaintenanceService:
    return MaintenanceService(
        UserRefreshTokenRepository(db),
        AdminRefreshTokenRepository(db),
        OverlayActionRepository(db),
        LiveEventRepository(db),
        db,
    )


def build_payment_service(
    db: DatabaseManager,
    provider: PaymentProviderInterface,
) -> PaymentServiceInterface:
    stars = settings.STARS_SETTINGS
    return PaymentService(
        PaymentRepository(db),
        UserRepository(db),
        WalletRepository(db),
        provider,
        db,
        stars_per_credit=stars.STARS_PER_CREDIT,
        min_credits=stars.MIN_CREDITS,
        max_credits=stars.MAX_CREDITS,
    )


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


def _pipeline_service(db: DatabaseManager, ctx: dict) -> GenerationPipelineService:
    return build_generation_pipeline_service(
        db,
        ctx["generation_provider"],
        input_buffer=ctx.get("input_buffer"),
        storage=ctx.get("object_storage"),
        result_signer=ctx.get("result_signer"),
    )


async def _dispatch_pending(ctx: dict) -> int:
    dispatched = 0
    async with session_scope() as session:
        db = DatabaseManager(session)
        service = _pipeline_service(db, ctx)
        repository = GenerationRepository(db)
        for generation in await repository.list_active(limit=100):
            if generation.status is not GenerationStatus.PENDING:
                continue
            result = await service.dispatch_generation(generation.id)
            if (
                result is not None
                and result.runpod_job_id
                and result.status is GenerationStatus.QUEUED
            ):
                dispatched += 1
    return dispatched


async def _poll_active(ctx: dict) -> int:
    polled = 0
    async with session_scope() as session:
        db = DatabaseManager(session)
        service = _pipeline_service(db, ctx)
        repository = GenerationRepository(db)
        provider = ctx["generation_provider"]
        for generation in await repository.list_active(limit=100):
            if generation.status not in (
                GenerationStatus.QUEUED,
                GenerationStatus.PROCESSING,
            ):
                continue
            if not generation.runpod_job_id:
                continue
            try:
                remote = await provider.status(generation.runpod_job_id)
                await service.sync_provider_status(generation.id, remote)
                polled += 1
            except Exception:
                logger.exception("Failed to poll generation %s", generation.id)
    return polled


async def _expire_stale_generations(ctx: dict) -> int:
    cutoff = datetime.now(UTC) - timedelta(
        seconds=settings.GENERATION_SETTINGS.GENERATION_STALE_SECONDS
    )
    async with session_scope() as session:
        db = DatabaseManager(session)
        service = _pipeline_service(db, ctx)
        expired = await service.expire_stale_generations(cutoff)
    if expired:
        logger.info("Expired %d stale generation(s)", expired)
    return expired


async def dispatch_generations_task(ctx: dict) -> int:
    count = await _dispatch_pending(ctx)
    if count:
        logger.info("Dispatched %d generation(s)", count)
    return count


async def dispatch_generation_task(ctx: dict, generation_id: str) -> bool:
    try:
        parsed_id = UUID(generation_id)
    except ValueError:
        logger.warning("Ignoring invalid generation id %r", generation_id)
        return False
    async with session_scope() as session:
        db = DatabaseManager(session)
        service = _pipeline_service(db, ctx)
        result = await service.dispatch_generation(parsed_id)
    return result is not None and result.status is GenerationStatus.QUEUED


async def poll_generations_task(ctx: dict) -> int:
    count = await _poll_active(ctx)
    if count:
        logger.info("Polled %d generation(s)", count)
    return count


async def reconcile_generations_task(ctx: dict) -> tuple[int, int]:
    await _expire_stale_generations(ctx)
    dispatched = await _dispatch_pending(ctx)
    polled = await _poll_active(ctx)
    return dispatched, polled


def _maintenance_service(db: DatabaseManager):
    return build_maintenance_service(db)


async def cleanup_expired_refresh_tokens_task(ctx: dict) -> int:
    deleted = 0
    async with session_scope() as session:
        deleted = await _maintenance_service(
            DatabaseManager(session)
        ).cleanup_refresh_tokens(
            datetime.now(UTC),
            batch_size=settings.MAINTENANCE_SETTINGS.CLEANUP_BATCH_SIZE,
        )
    logger.info("Cleaned up %d expired refresh token(s)", deleted)
    return deleted


async def expire_and_cleanup_overlay_actions_task(ctx: dict) -> tuple[int, int]:
    expired, deleted = 0, 0
    async with session_scope() as session:
        expired, deleted = await _maintenance_service(
            DatabaseManager(session)
        ).expire_and_cleanup_overlay_actions(
            datetime.now(UTC),
            retention_hours=(
                settings.MAINTENANCE_SETTINGS.OVERLAY_ACTION_RETENTION_HOURS
            ),
            batch_size=settings.MAINTENANCE_SETTINGS.CLEANUP_BATCH_SIZE,
        )
    logger.info(
        "Expired %d overdue and deleted %d old overlay action(s)",
        expired,
        deleted,
    )
    return expired, deleted


async def purge_old_live_events_task(ctx: dict) -> int:
    cutoff = datetime.now(UTC) - timedelta(
        days=settings.MAINTENANCE_SETTINGS.LIVE_EVENT_RETENTION_DAYS
    )
    deleted = 0
    async with session_scope() as session:
        deleted = await _maintenance_service(
            DatabaseManager(session)
        ).purge_old_live_events(
            cutoff,
            batch_size=settings.MAINTENANCE_SETTINGS.CLEANUP_BATCH_SIZE,
        )
    logger.info("Purged %d old live event(s)", deleted)
    return deleted


def _payment_scope(
    provider: PaymentProviderInterface,
) -> Callable[[], AbstractAsyncContextManager[PaymentServiceInterface]]:
    @asynccontextmanager
    async def scope():
        async with session_scope() as session:
            yield build_payment_service(DatabaseManager(session), provider)

    return scope


async def process_payment_retry_queue_task(ctx: dict) -> int:
    queue: RedisPaymentRetryQueue = ctx["payment_queue"]
    provider: TelegramStarsPayments = ctx["payment_provider"]
    processed = await PaymentRetryService(queue).process_retry_queue(
        _payment_scope(provider),
        batch_size=settings.MAINTENANCE_SETTINGS.PAYMENT_RETRY_BATCH_SIZE,
    )
    if processed:
        logger.info("Processed %d queued Stars payment(s)", processed)
    return processed


async def reconcile_stars_payments_task(ctx: dict) -> int:
    provider: TelegramStarsPayments = ctx["payment_provider"]
    processed = await PaymentReconciliationService().reconcile_payments(
        _payment_scope(provider),
        limit=settings.MAINTENANCE_SETTINGS.PAYMENT_RECONCILE_LIMIT,
        stale_after_seconds=settings.STARS_SETTINGS.PENDING_INVOICE_TTL_SECONDS,
    )
    logger.info("Reconciliation completed, recovered=%d", processed)
    return processed


async def on_startup(ctx: dict) -> None:
    from redis.asyncio import Redis

    redis = Redis.from_url(
        settings.REDIS_SETTINGS.REDIS_URL,
        decode_responses=True,
        socket_connect_timeout=2.0,
        socket_timeout=2.0,
    )
    ctx["redis"] = redis
    ctx["payment_queue"] = RedisPaymentRetryQueue(redis)
    ctx["payment_provider"] = TelegramStarsPayments()
    ctx["generation_provider"] = RunPodGenerationProvider()
    ctx["input_buffer"] = RedisGenerationInputBuffer(redis)
    ctx["object_storage"] = S3ObjectStorage()
    ctx["result_signer"] = build_result_upload_signer()


async def on_shutdown(ctx: dict) -> None:
    provider = ctx.get("payment_provider")
    if provider is not None:
        await provider.close()
    generation_provider = ctx.get("generation_provider")
    if generation_provider is not None:
        await generation_provider.aclose()
    redis = ctx.get("redis")
    if redis is not None:
        await redis.aclose()
