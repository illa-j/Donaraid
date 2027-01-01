from uuid import UUID

from arq.connections import ArqRedis, RedisSettings, create_pool
from redis.exceptions import RedisError

from domain.exceptions import ServiceUnavailableError
from ports.services import GenerationDispatchQueueInterface

DEFAULT_QUEUE_NAME = "donaraid:arq"


class ArqGenerationDispatchQueue(GenerationDispatchQueueInterface):
    def __init__(
        self,
        redis_url: str,
        *,
        queue_name: str = DEFAULT_QUEUE_NAME,
    ) -> None:
        self._redis_settings = RedisSettings.from_dsn(redis_url)
        self._queue_name = queue_name
        self._pool: ArqRedis | None = None

    async def _get_pool(self) -> ArqRedis:
        if self._pool is None:
            self._pool = await create_pool(
                self._redis_settings,
                default_queue_name=self._queue_name,
            )
        return self._pool

    async def enqueue(self, generation_id: UUID) -> None:
        try:
            pool = await self._get_pool()
            await pool.enqueue_job(
                "dispatch_generation_task",
                str(generation_id),
                _job_id=f"dispatch:{generation_id}",
                _queue_name=self._queue_name,
            )
        except (RedisError, OSError) as exc:
            raise ServiceUnavailableError(
                "Could not enqueue generation dispatch"
            ) from exc

    async def aclose(self) -> None:
        if self._pool is not None:
            pool = self._pool
            self._pool = None
            await pool.aclose()
