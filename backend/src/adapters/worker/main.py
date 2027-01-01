from typing import Any, ClassVar

from arq import cron
from arq.connections import RedisSettings

from adapters.settings import settings
from adapters.worker.tasks import (
    cleanup_expired_refresh_tokens_task,
    dispatch_generation_task,
    dispatch_generations_task,
    expire_and_cleanup_overlay_actions_task,
    on_shutdown,
    on_startup,
    poll_generations_task,
    process_payment_retry_queue_task,
    purge_old_live_events_task,
    reconcile_generations_task,
    reconcile_stars_payments_task,
)


class WorkerSettings:
    functions: ClassVar[list[Any]] = [
        cleanup_expired_refresh_tokens_task,
        expire_and_cleanup_overlay_actions_task,
        purge_old_live_events_task,
        process_payment_retry_queue_task,
        reconcile_stars_payments_task,
        dispatch_generation_task,
        dispatch_generations_task,
        poll_generations_task,
        reconcile_generations_task,
    ]
    cron_jobs: ClassVar[list[Any]] = [
        cron(
            cleanup_expired_refresh_tokens_task,
            minute=0,
            second=0,
            timeout=120,
            max_tries=1,
        ),
        cron(
            expire_and_cleanup_overlay_actions_task,
            minute=set(range(0, 60, 5)),
            second=0,
            run_at_startup=True,
            timeout=120,
            max_tries=1,
        ),
        cron(
            purge_old_live_events_task,
            hour=3,
            minute=30,
            second=0,
            timeout=600,
            max_tries=1,
        ),
        cron(
            process_payment_retry_queue_task,
            second=set(range(0, 60, 5)),
            run_at_startup=True,
            timeout=15,
            max_tries=1,
        ),
        cron(
            reconcile_stars_payments_task,
            second=0,
            run_at_startup=True,
            timeout=60,
            max_tries=1,
        ),
        cron(
            dispatch_generations_task,
            second=set(range(0, 60, 5)),
            run_at_startup=True,
            timeout=settings.GENERATION_SETTINGS.RUNPOD_TIMEOUT_SECONDS + 60,
            max_tries=1,
        ),
        cron(
            poll_generations_task,
            second=set(range(0, 60, 10)),
            run_at_startup=True,
            timeout=120,
            max_tries=1,
        ),
        cron(
            reconcile_generations_task,
            second=set(range(0, 60, 30)),
            run_at_startup=True,
            timeout=settings.GENERATION_SETTINGS.RUNPOD_TIMEOUT_SECONDS + 120,
            max_tries=1,
        ),
    ]
    redis_settings = RedisSettings.from_dsn(settings.REDIS_SETTINGS.REDIS_URL)
    queue_name = "donaraid:arq"
    on_startup = on_startup
    on_shutdown = on_shutdown
    max_jobs = 10
    job_timeout = max(1200, settings.GENERATION_SETTINGS.RUNPOD_TIMEOUT_SECONDS)
    keep_result = 60
