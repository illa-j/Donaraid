import logging
from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from uuid import UUID

from adapters.container import build_payment_service
from adapters.database import DatabaseManager, session_scope
from adapters.database.repositories import (
    AdminRefreshTokenRepository,
    AnimationRepository,
    CharacterRepository,
    GenerationRepository,
    LiveEventRepository,
    OverlayActionRepository,
    UserRefreshTokenRepository,
    WalletRepository,
)
from adapters.payments import RedisPaymentRetryQueue, TelegramStarsPayments
from adapters.redis import RedisGenerationInputBuffer
from adapters.runpod import RunPodGenerationProvider
from adapters.security import build_result_upload_signer
from adapters.settings import settings
from adapters.storage import S3ObjectStorage
from adapters.worker.payment_recovery import (
    PaymentServiceScope,
    process_retry_queue_once,
    reconcile_payments_once,
)
from domain.enums import GenerationStatus
from domain.services import MaintenanceService
from domain.services.generation_pipeline import GenerationPipelineService
from ports.services import PaymentProviderInterface

logger = logging.getLogger(__name__)


def _pipeline_service(db: DatabaseManager, ctx: dict) -> GenerationPipelineService:
    generation_settings = settings.GENERATION_SETTINGS
    return GenerationPipelineService(
        GenerationRepository(db),
        CharacterRepository(db),
        AnimationRepository(db),
        WalletRepository(db),
        ctx["generation_provider"],
        db,
        policy=generation_settings.policy(),
        input_buffer=ctx.get("input_buffer"),
        storage=ctx.get("object_storage"),
        result_signer=ctx.get("result_signer"),
        result_upload_base_url=generation_settings.GENERATION_RESULT_UPLOAD_BASE_URL,
        input_ttl_seconds=generation_settings.GENERATION_INPUT_TTL_SECONDS,
        max_inline_asset_bytes=generation_settings.GENERATION_MAX_INLINE_ASSET_BYTES,
        max_result_file_bytes=generation_settings.GENERATION_RESULT_MAX_FILE_BYTES,
        max_result_total_bytes=generation_settings.GENERATION_RESULT_MAX_TOTAL_BYTES,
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


def _maintenance_service(db: DatabaseManager) -> MaintenanceService:
    return MaintenanceService(
        UserRefreshTokenRepository(db),
        AdminRefreshTokenRepository(db),
        OverlayActionRepository(db),
        LiveEventRepository(db),
        db,
    )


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
) -> PaymentServiceScope:
    @asynccontextmanager
    async def scope():
        async with session_scope() as session:
            yield build_payment_service(DatabaseManager(session), provider)

    return scope


async def process_payment_retry_queue_task(ctx: dict) -> int:
    queue: RedisPaymentRetryQueue = ctx["payment_queue"]
    provider: TelegramStarsPayments = ctx["payment_provider"]
    processed = await process_retry_queue_once(
        queue,
        _payment_scope(provider),
        batch_size=settings.MAINTENANCE_SETTINGS.PAYMENT_RETRY_BATCH_SIZE,
    )
    if processed:
        logger.info("Processed %d queued Stars payment(s)", processed)
    return processed


async def reconcile_stars_payments_task(ctx: dict) -> int:
    provider: TelegramStarsPayments = ctx["payment_provider"]
    processed = await reconcile_payments_once(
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
