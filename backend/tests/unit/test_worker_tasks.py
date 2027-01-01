from contextlib import asynccontextmanager
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid7

from adapters.api.dependencies import live as live_dependencies
from adapters.arq import __main__ as worker_main
from adapters.arq import tasks
from adapters.arq.main import WorkerSettings
from adapters.redis import (
    RedisOverlayActionNotifier,
    overlay_notification_channel,
)


def _session_scope(session: object):
    @asynccontextmanager
    async def scope():
        yield session

    return scope


async def test_worker_maintenance_tasks_call_service(monkeypatch) -> None:
    session = object()
    monkeypatch.setattr(tasks, "session_scope", lambda: _session_scope(session)())
    service = AsyncMock()
    service.cleanup_refresh_tokens.return_value = 4
    service.expire_and_cleanup_overlay_actions.return_value = (2, 3)
    service.purge_old_live_events.return_value = 5
    monkeypatch.setattr(tasks, "_maintenance_service", lambda _db: service)

    assert await tasks.cleanup_expired_refresh_tokens_task({}) == 4
    assert service.cleanup_refresh_tokens.await_count == 1

    assert await tasks.expire_and_cleanup_overlay_actions_task({}) == (2, 3)
    assert service.expire_and_cleanup_overlay_actions.await_count == 1

    assert await tasks.purge_old_live_events_task({}) == 5
    call = service.purge_old_live_events.call_args
    assert call is not None
    cutoff = call.args[0]
    expected_days = tasks.settings.MAINTENANCE_SETTINGS.LIVE_EVENT_RETENTION_DAYS
    assert abs(
        (datetime.now(UTC) - cutoff) - timedelta(days=expected_days)
    ) < timedelta(seconds=5)


async def test_worker_payment_tasks_use_scopes(monkeypatch) -> None:
    payment_service = MagicMock()
    provider = MagicMock()
    session = object()
    monkeypatch.setattr(tasks, "session_scope", lambda: _session_scope(session)())
    monkeypatch.setattr(
        tasks, "build_payment_service", lambda db, provider_arg: payment_service
    )
    scope = tasks._payment_scope(provider)
    async with scope() as scoped:
        assert scoped is payment_service

    queue = object()
    retry_service = MagicMock()
    retry_service.process_retry_queue = AsyncMock(return_value=2)
    reconcile_service = MagicMock()
    reconcile_service.reconcile_payments = AsyncMock(return_value=1)
    monkeypatch.setattr(
        tasks,
        "PaymentRetryService",
        lambda queue_arg: retry_service if queue_arg is queue else None,
    )
    monkeypatch.setattr(
        tasks, "PaymentReconciliationService", lambda: reconcile_service
    )
    ctx = {"payment_queue": queue, "payment_provider": provider}
    assert await tasks.process_payment_retry_queue_task(ctx) == 2
    retry_service.process_retry_queue.assert_awaited_once()

    assert await tasks.reconcile_stars_payments_task(ctx) == 1
    reconcile_service.reconcile_payments.assert_awaited_once()


async def test_worker_startup_and_shutdown(monkeypatch) -> None:
    fake_redis = MagicMock()
    fake_redis.aclose = AsyncMock()
    monkeypatch.setattr(
        "redis.asyncio.Redis.from_url",
        lambda url, **kwargs: fake_redis,
    )
    fake_provider = MagicMock()
    fake_provider.close = AsyncMock()
    monkeypatch.setattr(tasks, "TelegramStarsPayments", lambda: fake_provider)
    fake_runpod = MagicMock()
    fake_runpod.aclose = AsyncMock()
    monkeypatch.setattr(tasks, "RunPodGenerationProvider", lambda: fake_runpod)
    ctx: dict = {}

    await tasks.on_startup(ctx)
    assert ctx["redis"] is fake_redis
    assert ctx["payment_provider"] is fake_provider
    assert ctx["payment_queue"] is not None
    assert ctx["generation_provider"] is fake_runpod
    await tasks.on_shutdown(ctx)
    fake_provider.close.assert_awaited_once()
    fake_runpod.aclose.assert_awaited_once()
    fake_redis.aclose.assert_awaited_once()
    await tasks.on_shutdown({})


def test_worker_main_entrypoint(monkeypatch) -> None:
    calls: list[str] = []

    class FakeWorker:
        async def async_run(self) -> None:
            calls.append("run")

    monkeypatch.setattr(worker_main, "run_worker", lambda settings: FakeWorker())
    worker_main.main()
    assert calls == ["run"]


class FakePublishRedis:
    def __init__(self) -> None:
        self.published: list[tuple[str, str]] = []

    async def publish(self, channel: str, message: str) -> int:
        self.published.append((channel, message))
        return 1


async def test_overlay_notifier_publishes_and_dependency_closes() -> None:
    redis = FakePublishRedis()
    notifier = RedisOverlayActionNotifier(redis)  # type: ignore[arg-type]
    overlay_id = uuid7()
    await notifier.notify(overlay_id)
    assert redis.published == [(overlay_notification_channel(overlay_id), "1")]

    try:
        notifier_instance = live_dependencies.get_overlay_notifier()
        assert notifier_instance is live_dependencies.get_overlay_notifier()
    finally:
        await live_dependencies.close_overlay_notifier()
    assert live_dependencies.get_overlay_notifier.cache_info().currsize == 0


async def test_individual_generation_dispatch_task(monkeypatch) -> None:
    from uuid import uuid7

    session = object()
    monkeypatch.setattr(tasks, "session_scope", lambda: _session_scope(session)())
    generation_id = uuid7()
    seen = []

    async def dispatch(gid):
        from domain.enums import GenerationStatus

        seen.append(gid)
        return SimpleNamespace(status=GenerationStatus.QUEUED)

    monkeypatch.setattr(
        tasks,
        "_pipeline_service",
        lambda db, ctx: SimpleNamespace(dispatch_generation=dispatch),
    )
    assert await tasks.dispatch_generation_task({}, str(generation_id)) is True
    assert seen == [generation_id]
    assert await tasks.dispatch_generation_task({}, "not-a-uuid") is False

    async def failed(gid):
        from domain.enums import GenerationStatus

        return SimpleNamespace(status=GenerationStatus.FAILED)

    monkeypatch.setattr(
        tasks,
        "_pipeline_service",
        lambda db, ctx: SimpleNamespace(dispatch_generation=failed),
    )
    assert await tasks.dispatch_generation_task({}, str(generation_id)) is False


def test_worker_settings_structure() -> None:
    assert len(WorkerSettings.functions) == 9
    assert len(WorkerSettings.cron_jobs) == 8
    assert WorkerSettings.queue_name == "donaraid:arq"


async def test_generation_dispatch_task_filters_pending(monkeypatch) -> None:
    from types import SimpleNamespace

    from domain.enums import GenerationStatus

    session = object()
    monkeypatch.setattr(tasks, "session_scope", lambda: _session_scope(session)())
    pending_id = uuid7()
    queued_id = uuid7()
    generations = [
        SimpleNamespace(id=pending_id, status=GenerationStatus.PENDING),
        SimpleNamespace(id=queued_id, status=GenerationStatus.QUEUED),
    ]

    class FakeRepo:
        def __init__(self, _db) -> None:
            pass

        async def list_active(self, limit: int = 100):
            return generations

    async def dispatch(gid):
        assert gid == pending_id
        return SimpleNamespace(runpod_job_id="job-1", status=GenerationStatus.QUEUED)

    fake_service = SimpleNamespace(dispatch_generation=dispatch)
    monkeypatch.setattr(tasks, "GenerationRepository", FakeRepo)
    monkeypatch.setattr(tasks, "_pipeline_service", lambda db, ctx: fake_service)
    ctx = {"generation_provider": object()}
    assert await tasks.dispatch_generations_task(ctx) == 1

    async def no_submit(_gid):
        return SimpleNamespace(runpod_job_id=None, status=GenerationStatus.FAILED)

    fake_service.dispatch_generation = no_submit
    assert await tasks.dispatch_generations_task(ctx) == 0


async def test_generation_poll_task_handles_errors_and_reconcile(monkeypatch) -> None:
    from types import SimpleNamespace

    from domain.enums import GenerationStatus

    session = object()
    monkeypatch.setattr(tasks, "session_scope", lambda: _session_scope(session)())
    job_id = uuid7()
    error_id = uuid7()
    generations = [
        SimpleNamespace(
            id=job_id,
            status=GenerationStatus.QUEUED,
            runpod_job_id="job-1",
        ),
        SimpleNamespace(
            id=error_id,
            status=GenerationStatus.PROCESSING,
            runpod_job_id="job-error",
        ),
        SimpleNamespace(
            id=uuid7(),
            status=GenerationStatus.PROCESSING,
            runpod_job_id=None,
        ),
        SimpleNamespace(
            id=uuid7(),
            status=GenerationStatus.PENDING,
            runpod_job_id=None,
        ),
    ]

    class FakeRepo:
        def __init__(self, _db) -> None:
            pass

        async def list_active(self, limit: int = 100):
            return generations

    class FakeProvider:
        async def status(self, rid: str):
            if rid == "job-error":
                raise RuntimeError("provider down")
            return SimpleNamespace(status="in_progress")

    synced: list = []

    async def sync(gid, remote):
        synced.append((gid, remote))

    fake_service = SimpleNamespace(sync_provider_status=sync)
    monkeypatch.setattr(tasks, "GenerationRepository", FakeRepo)
    monkeypatch.setattr(tasks, "_pipeline_service", lambda db, ctx: fake_service)
    ctx = {"generation_provider": FakeProvider()}
    assert await tasks.poll_generations_task(ctx) == 1
    assert synced == [(job_id, synced[0][1])]

    dispatch_mock = AsyncMock(return_value=2)
    poll_mock = AsyncMock(return_value=3)
    expire_mock = AsyncMock(return_value=1)
    monkeypatch.setattr(tasks, "_dispatch_pending", dispatch_mock)
    monkeypatch.setattr(tasks, "_poll_active", poll_mock)
    monkeypatch.setattr(tasks, "_expire_stale_generations", expire_mock)
    assert await tasks.reconcile_generations_task(ctx) == (2, 3)
    expire_mock.assert_awaited_once_with(ctx)


async def test_generation_expire_stale_task_uses_setting(monkeypatch) -> None:
    from types import SimpleNamespace

    session = object()
    monkeypatch.setattr(tasks, "session_scope", lambda: _session_scope(session)())
    expire = AsyncMock(return_value=2)
    fake_service = SimpleNamespace(expire_stale_generations=expire)
    monkeypatch.setattr(tasks, "_pipeline_service", lambda db, ctx: fake_service)
    ctx = {"generation_provider": object()}
    assert await tasks._expire_stale_generations(ctx) == 2
    cutoff = expire.call_args.args[0]
    expected = timedelta(
        seconds=tasks.settings.GENERATION_SETTINGS.GENERATION_STALE_SECONDS
    )
    assert abs((datetime.now(UTC) - cutoff) - expected) < timedelta(seconds=5)
