from datetime import datetime
from uuid import UUID

from domain.entities import Generation, GenerationDraft
from domain.enums import GenerationStatus
from domain.services.generation_lifecycle import GenerationLifecycleService
from domain.services.generation_policy import (
    DEFAULT_GENERATION_POLICY,
    GenerationPolicy,
)
from domain.services.generation_worker import GenerationWorkerService
from ports.repositories import (
    AnimationRepositoryInterface,
    CharacterRepositoryInterface,
    GenerationRepositoryInterface,
    UnitOfWorkInterface,
    WalletRepositoryInterface,
)
from ports.services import (
    CharacterModelProviderInterface,
    GenerationProviderInterface,
    ProviderJobStatus,
)


class GenerationPipelineService:
    """Thin composition facade over generation lifecycle and worker services."""

    def __init__(
        self,
        repository: GenerationRepositoryInterface,
        character_repository: CharacterRepositoryInterface,
        animation_repository: AnimationRepositoryInterface,
        wallet_repository: WalletRepositoryInterface,
        generation_provider: GenerationProviderInterface,
        character_provider: CharacterModelProviderInterface,
        uow: UnitOfWorkInterface,
        policy: GenerationPolicy | None = None,
    ) -> None:
        resolved_policy = policy or DEFAULT_GENERATION_POLICY
        self.repository = repository
        self.policy = resolved_policy
        self.lifecycle = GenerationLifecycleService(
            repository,
            character_repository,
            wallet_repository,
            generation_provider,
            uow,
            resolved_policy,
        )
        self.worker = GenerationWorkerService(
            repository,
            character_repository,
            animation_repository,
            generation_provider,
            character_provider,
            self.lifecycle,
            uow,
            resolved_policy,
        )

    def options(self) -> dict[str, object]:
        return self.policy.options()

    async def create_for_user(
        self, user_id: UUID, draft: GenerationDraft
    ) -> Generation:
        return await self.lifecycle.create_for_user(user_id, draft)

    async def retry_for_user(self, user_id: UUID, generation_id: UUID) -> Generation:
        return await self.lifecycle.retry_for_user(user_id, generation_id)

    async def fail_generation(
        self,
        generation_id: UUID,
        error: str,
        status: GenerationStatus = GenerationStatus.FAILED,
    ) -> Generation | None:
        return await self.lifecycle.fail_generation(generation_id, error, status)

    async def expire_stale_generations(
        self, created_before: datetime, *, limit: int = 100
    ) -> int:
        return await self.lifecycle.expire_stale_generations(
            created_before, limit=limit
        )

    async def dispatch_generation(self, generation_id: UUID) -> Generation | None:
        return await self.worker.dispatch_generation(generation_id)

    async def sync_provider_status(
        self, generation_id: UUID, remote: ProviderJobStatus
    ) -> Generation | None:
        return await self.worker.sync_provider_status(generation_id, remote)

    async def sync_job(self, job_id: str) -> Generation | None:
        return await self.worker.sync_job(job_id)
