import logging
import secrets
from urllib.parse import urlparse
from uuid import UUID, uuid7

from domain.entities import Generation, GenerationDraft
from domain.enums import GenerationStatus, GenerationType, TransactionType
from domain.exceptions import (
    ConflictError,
    InsufficientBalanceError,
    NotFoundError,
    ValidationError,
)
from domain.services.generation_policy import (
    DEFAULT_GENERATION_POLICY,
    GenerationPolicy,
)
from domain.validators.generation import (
    ANIMATION_PROVIDER_VALUE,
    CHARACTER_PROVIDER_VALUES,
    CLIP_NAME_REGEX,
)
from ports.repositories import (
    CharacterRepositoryInterface,
    GenerationRepositoryInterface,
    UnitOfWorkInterface,
    WalletRepositoryInterface,
)
from ports.services import GenerationProviderInterface

logger = logging.getLogger(__name__)
_ACTIVE = (
    GenerationStatus.PENDING,
    GenerationStatus.QUEUED,
    GenerationStatus.PROCESSING,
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
    ) -> None:
        self.repository = repository
        self.character_repository = character_repository
        self.wallet_repository = wallet_repository
        self.generation_provider = generation_provider
        self.uow = uow
        self.policy = policy or DEFAULT_GENERATION_POLICY

    @staticmethod
    def _validate_image_url(value: str | None) -> str:
        if not value:
            raise ValidationError("input_image_url", "Reference image is required")
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValidationError("input_image_url", "Reference image URL is invalid")
        return value

    def _validate_prompt(self, prompt: str | None) -> str:
        cleaned = (prompt or "").strip()
        if not cleaned:
            raise ValidationError("prompt", "Prompt is required")
        if len(cleaned) > self.policy.max_prompt_length:
            raise ValidationError(
                "prompt",
                f"Prompt must be {self.policy.max_prompt_length} characters or fewer",
            )
        return cleaned

    async def _build_generation(
        self, user_id: UUID, draft: GenerationDraft
    ) -> Generation:
        prompt = self._validate_prompt(draft.prompt)
        if draft.type is GenerationType.CHARACTER:
            if draft.provider not in CHARACTER_PROVIDER_VALUES:
                raise ValidationError(
                    "provider", "Choose a supported character provider"
                )
            if (
                draft.character_id is not None
                or draft.duration_seconds is not None
                or draft.clip_name is not None
                or draft.is_loop is not None
            ):
                raise ValidationError(
                    "type", "Character generation does not accept animation options"
                )
            provider = str(draft.provider)
            return Generation(
                id=uuid7(),
                user_id=user_id,
                type=GenerationType.CHARACTER,
                status=GenerationStatus.PENDING,
                prompt=prompt,
                input_image_url=self._validate_image_url(draft.input_image_url),
                provider=provider,
                progress=0,
                credits_spent=self.policy.character_cost(provider),
                seed=secrets.randbits(63),
            )
        if draft.provider not in (None, ANIMATION_PROVIDER_VALUE):
            raise ValidationError("provider", "Unsupported animation provider")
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
        duration = draft.duration_seconds
        if duration is None or not (
            self.policy.duration_min_seconds
            <= duration
            <= self.policy.duration_max_seconds
        ):
            raise ValidationError(
                "duration_seconds",
                f"Duration must be between {self.policy.duration_min_seconds} "
                f"and {self.policy.duration_max_seconds} seconds",
            )
        clip_name = (draft.clip_name or "").strip()
        if (
            not clip_name
            or len(clip_name) > self.policy.max_clip_name_length
            or not CLIP_NAME_REGEX.fullmatch(clip_name)
        ):
            raise ValidationError("clip_name", "Clip name must be a lowercase slug")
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
        )

    async def create_for_user(
        self, user_id: UUID, draft: GenerationDraft
    ) -> Generation:
        generation = await self._build_generation(user_id, draft)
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

    async def _refund(self, generation: Generation) -> None:
        if generation.credits_spent <= 0:
            return
        await self.wallet_repository.credit(
            generation.user_id,
            generation.credits_spent,
            type=TransactionType.REFUND,
            description=f"Refund generation {generation.id}",
            generation_id=generation.id,
        )

    async def cancel_for_user(self, user_id: UUID, generation_id: UUID) -> Generation:
        generation = await self.repository.find_by_id(generation_id, for_update=True)
        if generation is None or generation.user_id != user_id:
            raise NotFoundError("Generation not found")
        if generation.status not in _ACTIVE:
            raise ConflictError("Generation is already finished")
        if generation.status is GenerationStatus.PROCESSING:
            if not generation.runpod_job_id:
                raise ConflictError("Generation cannot be cancelled")
            if not await self.generation_provider.cancel(generation.runpod_job_id):
                raise ConflictError("Generation is still processing")
        try:
            finished = await self.repository.finish(
                generation.id, GenerationStatus.CANCELLED
            )
            if not finished:
                raise ConflictError("Generation is already finished")
            await self._refund(generation)
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
        updated = await self.repository.find_by_id(generation.id)
        if updated is None:
            raise NotFoundError("Generation not found")
        return updated

    async def retry_for_user(self, user_id: UUID, generation_id: UUID) -> Generation:
        original = await self.repository.find_by_id_for_user(generation_id, user_id)
        if original is None:
            raise NotFoundError("Generation not found")
        if original.status in _ACTIVE:
            raise ConflictError("Generation is still running")
        draft = GenerationDraft(
            type=original.type,
            provider=(
                original.provider if original.type is GenerationType.CHARACTER else None
            ),
            prompt=original.prompt,
            input_image_url=(
                original.input_image_url
                if original.type is GenerationType.CHARACTER
                else None
            ),
            character_id=(
                original.character_id
                if original.type is GenerationType.ANIMATION
                else None
            ),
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
        if generation.status not in _ACTIVE:
            await self.uow.rollback()
            return generation
        try:
            finished = await self.repository.finish(
                generation.id, status, error=error[:500]
            )
            if not finished:
                await self.uow.rollback()
                return await self.repository.find_by_id(generation.id)
            await self._refund(generation)
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
        return await self.repository.find_by_id(generation.id)
