from datetime import datetime
from uuid import UUID

from domain.entities import (
    Generation,
    GenerationDraft,
    GenerationResultUpload,
)
from domain.enums import GenerationStatus
from domain.services.generation_lifecycle import (
    DEFAULT_INPUT_TTL_SECONDS,
    GenerationLifecycleService,
)
from domain.services.generation_policy import (
    DEFAULT_GENERATION_POLICY,
    GenerationPolicy,
)
from domain.services.generation_worker import (
    DEFAULT_MAX_INLINE_ASSET_BYTES,
    DEFAULT_MAX_RESULT_FILE_BYTES,
    DEFAULT_MAX_RESULT_TOTAL_BYTES,
    DEFAULT_RESULT_UPLOAD_BASE_URL,
    GenerationWorkerService,
)
from ports.repositories import (
    AnimationRepositoryInterface,
    CharacterRepositoryInterface,
    GenerationRepositoryInterface,
    UnitOfWorkInterface,
    WalletRepositoryInterface,
)
from ports.services import (
    GenerationInputBufferInterface,
    GenerationProviderInterface,
    GenerationResultSignerInterface,
    ObjectStorageInterface,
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
        uow: UnitOfWorkInterface,
        policy: GenerationPolicy | None = None,
        *,
        input_buffer: GenerationInputBufferInterface | None = None,
        storage: ObjectStorageInterface | None = None,
        result_signer: GenerationResultSignerInterface | None = None,
        result_upload_base_url: str = DEFAULT_RESULT_UPLOAD_BASE_URL,
        input_ttl_seconds: int = DEFAULT_INPUT_TTL_SECONDS,
        max_inline_asset_bytes: int = DEFAULT_MAX_INLINE_ASSET_BYTES,
        max_result_file_bytes: int = DEFAULT_MAX_RESULT_FILE_BYTES,
        max_result_total_bytes: int = DEFAULT_MAX_RESULT_TOTAL_BYTES,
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
            input_buffer=input_buffer,
            input_ttl_seconds=input_ttl_seconds,
        )
        self.worker = GenerationWorkerService(
            repository,
            character_repository,
            animation_repository,
            generation_provider,
            self.lifecycle,
            uow,
            resolved_policy,
            input_buffer=input_buffer,
            storage=storage,
            result_signer=result_signer,
            result_upload_base_url=result_upload_base_url,
            max_inline_asset_bytes=max_inline_asset_bytes,
            max_result_file_bytes=max_result_file_bytes,
            max_result_total_bytes=max_result_total_bytes,
        )

    def options(self) -> dict[str, object]:
        return self.policy.options()

    async def create_for_user(
        self, user_id: UUID, draft: GenerationDraft
    ) -> Generation:
        return await self.lifecycle.create_for_user(user_id, draft)

    async def create_character_for_user(
        self,
        user_id: UUID,
        draft: GenerationDraft,
        *,
        idempotency_key: str | None = None,
    ) -> Generation:
        return await self.lifecycle.create_character_for_user(
            user_id, draft, idempotency_key=idempotency_key
        )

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

    def verify_result_token(self, generation_id: UUID, token: str) -> bool:
        return self.worker.verify_result_token(generation_id, token)

    async def complete_result_upload(
        self,
        generation_id: UUID,
        token: str,
        upload: GenerationResultUpload,
    ) -> Generation:
        return await self.worker.complete_result_upload(generation_id, token, upload)

    async def sync_provider_status(
        self, generation_id: UUID, remote: ProviderJobStatus
    ) -> Generation | None:
        return await self.worker.sync_provider_status(generation_id, remote)

    async def sync_job(self, job_id: str) -> Generation | None:
        return await self.worker.sync_job(job_id)
