from abc import abstractmethod
from datetime import datetime
from uuid import UUID

from domain.entities import Generation
from domain.enums import GenerationStatus, GenerationType
from ports.repositories import UserOwnedRepositoryInterface


class GenerationRepositoryInterface(UserOwnedRepositoryInterface[Generation]):
    @abstractmethod
    async def find_by_id(
        self, generation_id: UUID, *, for_update: bool = False
    ) -> Generation | None: ...

    @abstractmethod
    async def find_by_runpod_job_id(self, runpod_job_id: str) -> Generation | None: ...

    @abstractmethod
    async def find_by_idempotency_key(
        self, user_id: UUID, idempotency_key: str
    ) -> Generation | None: ...

    @abstractmethod
    async def list_by_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        type: GenerationType | None = None,
        status: GenerationStatus | None = None,
    ) -> list[Generation]: ...

    @abstractmethod
    async def list_active(self, limit: int = 500) -> list[Generation]: ...

    @abstractmethod
    async def list_stale_active(
        self, created_before: datetime, limit: int = 100
    ) -> list[Generation]: ...

    @abstractmethod
    async def claim_for_submit(self, generation_id: UUID) -> bool: ...

    @abstractmethod
    async def set_submitted(
        self,
        generation_id: UUID,
        runpod_job_id: str,
        runpod_endpoint_id: str | None = None,
    ) -> bool: ...

    @abstractmethod
    async def finish(
        self,
        generation_id: UUID,
        status: GenerationStatus,
        *,
        error: str | None = None,
        character_id: UUID | None = None,
        animation_id: UUID | None = None,
        result: dict[str, object] | None = None,
        duration_ms: int | None = None,
        completed_at: datetime | None = None,
    ) -> bool: ...

    @abstractmethod
    async def mark_stage(self, generation_id: UUID, stage: str) -> bool: ...

    @abstractmethod
    async def mark_queued_on_gpu(self, generation_id: UUID) -> bool: ...

    @abstractmethod
    async def mark_processing(
        self, generation_id: UUID, progress: int | None = None
    ) -> bool: ...
