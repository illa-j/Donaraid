import secrets
from datetime import datetime
from uuid import UUID, uuid7

from domain.constants.generation import (
    ACTIVE_GENERATION_STATUSES,
    ANIMATION_PROVIDER_VALUE,
)
from domain.entities import Generation, GenerationDraft
from domain.enums import (
    GenerationStatus,
    GenerationType,
    TransactionType,
)
from domain.exceptions import (
    ConflictError,
    DuplicateIdempotencyKeyError,
    InsufficientBalanceError,
    NotFoundError,
    ValidationError,
)
from domain.policies.generation import (
    DEFAULT_GENERATION_POLICY,
    GenerationPolicy,
    GenerationRuntimePolicy,
)
from domain.validators.generation import (
    validate_animation_options,
    validate_character_options,
    validate_idempotency_key,
    validate_prompt,
)
from ports.repositories import (
    CharacterRepositoryInterface,
    GenerationRepositoryInterface,
    UnitOfWorkInterface,
    WalletRepositoryInterface,
)
from ports.services import (
    GenerationInputBufferInterface,
    GenerationProviderInterface,
)


class GenerationLifecycleService:
    def __init__(
        self,
        repository: GenerationRepositoryInterface,
        character_repository: CharacterRepositoryInterface,
        wallet_repository: WalletRepositoryInterface,
        generation_provider: GenerationProviderInterface,
        uow: UnitOfWorkInterface,
        policy: GenerationPolicy | None = None,
        *,
        input_buffer: GenerationInputBufferInterface | None = None,
        runtime_policy: GenerationRuntimePolicy | None = None,
    ) -> None:
        self.repository = repository
        self.character_repository = character_repository
        self.wallet_repository = wallet_repository
        self.generation_provider = generation_provider
        self.uow = uow
        self.policy = policy or DEFAULT_GENERATION_POLICY
        self.input_buffer = input_buffer
        self.runtime_policy = runtime_policy or GenerationRuntimePolicy()

    async def _load_character_for_animation(
        self, user_id: UUID, draft: GenerationDraft
    ) -> None:
        if draft.character_id is None:
            raise ValidationError("character_id", "Choose a character")
        character = await self.character_repository.find_by_id_for_user(
            draft.character_id, user_id
        )
        if character is None:
            raise NotFoundError("Character not found")
        if not character.is_rigged:
            raise ValidationError(
                "character_id",
                "Character must be rigged before generating animations",
            )

    async def _build_generation(
        self,
        user_id: UUID,
        draft: GenerationDraft,
        *,
        idempotency_key: str | None = None,
    ) -> Generation:
        prompt = validate_prompt(draft.prompt, max_length=self.policy.max_prompt_length)
        if draft.type is GenerationType.CHARACTER:
            validate_character_options(draft)
            provider = str(draft.provider)
            return Generation(
                id=uuid7(),
                user_id=user_id,
                type=GenerationType.CHARACTER,
                status=GenerationStatus.PENDING,
                prompt=prompt,
                input_image_url=None,
                provider=provider,
                progress=0,
                credits_spent=self.policy.character_cost(provider),
                seed=secrets.randbits(63),
                idempotency_key=idempotency_key,
            )
        duration, clip_name = validate_animation_options(draft, self.policy)
        await self._load_character_for_animation(user_id, draft)
        return Generation(
            id=uuid7(),
            user_id=user_id,
            type=GenerationType.ANIMATION,
            status=GenerationStatus.PENDING,
            prompt=prompt,
            character_id=draft.character_id,
            provider=ANIMATION_PROVIDER_VALUE,
            progress=0,
            credits_spent=self.policy.animation_cost_credits,
            duration_seconds=duration,
            clip_name=clip_name,
            is_loop=bool(draft.is_loop),
            seed=secrets.randbits(63),
            idempotency_key=idempotency_key,
        )

    async def _create_and_debit(
        self, user_id: UUID, generation: Generation
    ) -> Generation:
        try:
            created = await self.repository.create(generation)
            try:
                await self.wallet_repository.debit(
                    user_id,
                    generation.credits_spent,
                    type=TransactionType.SPEND,
                    description=f"Generation {created.id}",
                    generation_id=created.id,
                )
            except InsufficientBalanceError as exc:
                raise InsufficientBalanceError(
                    "Not enough credits in your wallet. "
                    f"This job costs {generation.credits_spent} credits."
                ) from exc
            await self.uow.commit()
            return created
        except Exception:
            await self.uow.rollback()
            raise

    async def create_for_user(
        self, user_id: UUID, draft: GenerationDraft
    ) -> Generation:
        if draft.type is GenerationType.CHARACTER:
            return await self.create_character_for_user(user_id, draft)
        generation = await self._build_generation(user_id, draft)
        return await self._create_and_debit(user_id, generation)

    async def create_character_for_user(
        self,
        user_id: UUID,
        draft: GenerationDraft,
        *,
        idempotency_key: str | None = None,
    ) -> Generation:
        key = validate_idempotency_key(idempotency_key)
        if key is not None:
            existing = await self.repository.find_by_idempotency_key(user_id, key)
            if existing is not None:
                return existing
        generation = await self._build_generation(user_id, draft, idempotency_key=key)
        if generation.type is not GenerationType.CHARACTER:
            raise ValidationError("type", "Character generation is required")
        if draft.input_image is None:
            raise ValidationError("input_image", "Reference image is required")
        if self.input_buffer is None:
            raise ValidationError(
                "input_image", "Generation input buffer is not configured"
            )
        await self.input_buffer.store(
            generation.id,
            draft.input_image,
            ttl_seconds=self.runtime_policy.input_ttl_seconds,
        )
        try:
            return await self._create_and_debit(user_id, generation)
        except DuplicateIdempotencyKeyError:
            await self.input_buffer.delete(generation.id)
            existing = await self.repository.find_by_idempotency_key(user_id, key)  # type: ignore[arg-type]
            if existing is not None:
                return existing
            raise
        except Exception:
            await self.input_buffer.delete(generation.id)
            raise

    async def retry_for_user(self, user_id: UUID, generation_id: UUID) -> Generation:
        original = await self.repository.find_by_id_for_user(generation_id, user_id)
        if original is None:
            raise NotFoundError("Generation not found")
        if original.status in ACTIVE_GENERATION_STATUSES:
            raise ConflictError("Generation is still running")
        if original.type is GenerationType.CHARACTER:
            raise ValidationError(
                "type",
                "Upload a new photo to retry a character generation",
            )
        draft = GenerationDraft(
            type=original.type,
            provider=None,
            prompt=original.prompt,
            character_id=original.character_id,
            duration_seconds=original.duration_seconds,
            clip_name=original.clip_name,
            is_loop=original.is_loop,
        )
        return await self.create_for_user(user_id, draft)

    async def fail_generation(
        self,
        generation_id: UUID,
        error: str,
        status: GenerationStatus = GenerationStatus.FAILED,
    ) -> Generation | None:
        generation = await self.repository.find_by_id(generation_id, for_update=True)
        if generation is None:
            return None
        if generation.status not in ACTIVE_GENERATION_STATUSES:
            await self.uow.rollback()
            return generation
        try:
            finished = await self.repository.finish(
                generation.id, status, error=error[:500]
            )
            if not finished:
                await self.uow.rollback()
                return await self.repository.find_by_id(generation.id)
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
        return await self.repository.find_by_id(generation.id)

    async def expire_stale_generations(
        self, created_before: datetime, *, limit: int = 100
    ) -> int:
        stale = await self.repository.list_stale_active(created_before, limit=limit)
        expired = 0
        for generation in stale:
            result = await self.fail_generation(
                generation.id,
                "Generation timed out",
                GenerationStatus.TIMED_OUT,
            )
            if result is not None and result.status is GenerationStatus.TIMED_OUT:
                expired += 1
                if (
                    self.input_buffer is not None
                    and generation.type is GenerationType.CHARACTER
                ):
                    await self.input_buffer.delete(generation.id)
        return expired
