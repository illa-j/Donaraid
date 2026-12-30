import logging
from uuid import UUID, uuid7

from domain.entities import Animation, Character, Generation
from domain.enums import GenerationStatus, GenerationType
from domain.exceptions import NotFoundError, ValidationError
from domain.services.generation_helpers import (
    name_from_prompt,
    optional_int,
    optional_url,
)
from domain.services.generation_lifecycle import GenerationLifecycleService
from domain.services.generation_policy import (
    DEFAULT_GENERATION_POLICY,
    GenerationPolicy,
)
from domain.validators.generation import ANIMATION_PROVIDER_VALUE
from ports.repositories import (
    AnimationRepositoryInterface,
    CharacterRepositoryInterface,
    GenerationRepositoryInterface,
    UnitOfWorkInterface,
)
from ports.services import (
    CharacterModelProviderInterface,
    GenerationProviderInterface,
    ProviderJobStatus,
)

logger = logging.getLogger(__name__)
_ACTIVE_STATUSES = (
    GenerationStatus.PENDING,
    GenerationStatus.QUEUED,
    GenerationStatus.PROCESSING,
)
_PROVIDER_FAILURE_STATUS = {
    "failed": GenerationStatus.FAILED,
    "cancelled": GenerationStatus.CANCELLED,
    "timed_out": GenerationStatus.TIMED_OUT,
}


class GenerationWorkerService:
    def __init__(
        self,
        repository: GenerationRepositoryInterface,
        character_repository: CharacterRepositoryInterface,
        animation_repository: AnimationRepositoryInterface,
        generation_provider: GenerationProviderInterface,
        character_provider: CharacterModelProviderInterface,
        lifecycle: GenerationLifecycleService,
        uow: UnitOfWorkInterface,
        policy: GenerationPolicy | None = None,
    ) -> None:
        self.repository = repository
        self.character_repository = character_repository
        self.animation_repository = animation_repository
        self.generation_provider = generation_provider
        self.character_provider = character_provider
        self.lifecycle = lifecycle
        self.uow = uow
        self.policy = policy or DEFAULT_GENERATION_POLICY

    async def _build_task_payload(
        self, generation: Generation
    ) -> tuple[str, dict[str, object]]:
        payload_base: dict[str, object] = {
            "generation_id": str(generation.id),
            "prompt": generation.prompt,
            "seed": generation.seed or 0,
            "generate_rig": True,
            "idle": {
                "enabled": True,
                "prompt": self.policy.idle_prompt,
                "loop": True,
            },
        }
        if generation.type is GenerationType.CHARACTER:
            if generation.provider == "hunyuan":
                return (
                    "character_generate",
                    {**payload_base, "image_url": generation.input_image_url},
                )
            if generation.provider == "hy3d36":
                if not generation.prompt or not generation.input_image_url:
                    raise ValidationError("prompt", "Invalid character generation")
                assets = await self.character_provider.generate(
                    prompt=generation.prompt,
                    image_url=generation.input_image_url,
                    seed=generation.seed or 0,
                )
                return (
                    "character_finish",
                    {
                        **payload_base,
                        "static_glb_url": assets.static_glb_url,
                        "preview_url": assets.preview_url,
                        "source_metadata": assets.metadata,
                    },
                )
            raise ValidationError("provider", "Unsupported character provider")
        if generation.character_id is None:
            raise ValidationError("character_id", "Animation has no character")
        character = await self.character_repository.get_by_id(generation.character_id)
        if (
            character is None
            or not character.is_rigged
            or not character.rigged_model_url
            or not character.rig_fbx_url
        ):
            raise ValidationError(
                "character_id", "Character is missing rigged model files"
            )
        return (
            "animation_generate",
            {
                "prompt": generation.prompt,
                "seed": generation.seed or 0,
                "duration": generation.duration_seconds,
                "clip_name": generation.clip_name,
                "loop": bool(generation.is_loop),
                "character_glb_url": character.rigged_model_url,
                "character_fbx_url": character.rig_fbx_url,
                "character_id": str(character.id),
            },
        )

    async def dispatch_generation(self, generation_id: UUID) -> Generation | None:
        generation = await self.repository.find_by_id(generation_id)
        if generation is None or generation.status is not GenerationStatus.PENDING:
            return generation
        if not await self.repository.claim_for_submit(generation_id):
            await self.uow.rollback()
            return await self.repository.find_by_id(generation_id)
        await self.uow.commit()
        generation = await self.repository.find_by_id(generation_id)
        if generation is None:
            return None
        try:
            task, payload = await self._build_task_payload(generation)
            job_id = await self.generation_provider.submit(task, payload)
            await self.repository.set_submitted(
                generation.id,
                job_id,
                self.policy.runpod_endpoint_id or None,
            )
            await self.repository.mark_stage(generation.id, "submitted")
            await self.uow.commit()
        except Exception as exc:
            await self.uow.rollback()
            logger.exception("Failed to dispatch generation %s", generation_id)
            return await self.lifecycle.fail_generation(
                generation.id, str(exc) or "Failed to submit generation job"
            )
        return await self.repository.find_by_id(generation_id)

    async def _complete(
        self, generation: Generation, output: dict[str, object]
    ) -> Generation | None:
        locked = await self.repository.find_by_id(generation.id, for_update=True)
        if locked is None or locked.status not in _ACTIVE_STATUSES:
            await self.uow.rollback()
            return locked
        try:
            if locked.type is GenerationType.CHARACTER:
                model_url = (
                    optional_url(output.get("model_glb_url"))
                    or optional_url(output.get("rigged_glb_url"))
                    or optional_url(output.get("static_glb_url"))
                )
                if model_url is None:
                    raise ValidationError("result", "Character result has no GLB URL")
                rig_raw = output.get("rig")
                rig = rig_raw if isinstance(rig_raw, dict) else {}
                rigged_glb = optional_url(output.get("rigged_glb_url"))
                character = await self.character_repository.create(
                    Character(
                        id=uuid7(),
                        user_id=locked.user_id,
                        name=name_from_prompt(locked.prompt, "New character"),
                        description=locked.prompt,
                        model_url=model_url,
                        preview_url=optional_url(output.get("preview_url")),
                        rig_fbx_url=optional_url(output.get("rigged_fbx_url")),
                        rigged_model_url=rigged_glb,
                        is_rigged=bool(rig.get("ok")) and rigged_glb is not None,
                        asset_meta={
                            "provider": locked.provider,
                            "clips": output.get("clips"),
                            "rig": rig,
                        },
                    )
                )
                finished = await self.repository.finish(
                    locked.id,
                    GenerationStatus.COMPLETED,
                    character_id=character.id,
                    result=output,
                    duration_ms=optional_int(output.get("duration_ms")),
                )
            else:
                if locked.character_id is None:
                    raise ValidationError("character_id", "Animation has no character")
                character = await self.character_repository.get_by_id(
                    locked.character_id
                )
                if character is None:
                    raise NotFoundError("Character not found")
                merged_url = optional_url(output.get("model_glb_url"))
                clip_url = (
                    optional_url(output.get("clip_glb_url"))
                    or optional_url(output.get("clip_url"))
                    or merged_url
                )
                if clip_url is None:
                    raise ValidationError("result", "Animation result has no GLB URL")
                metadata_raw = output.get("metadata")
                metadata = metadata_raw if isinstance(metadata_raw, dict) else {}
                duration_ms = optional_int(
                    output.get("duration_ms") or metadata.get("duration_ms")
                )
                animation = await self.animation_repository.create(
                    Animation(
                        id=uuid7(),
                        character_id=character.id,
                        name=locked.clip_name or "Animation",
                        description=locked.prompt,
                        file_url=clip_url,
                        duration_ms=duration_ms,
                        clip_name=locked.clip_name,
                        is_loop=bool(locked.is_loop),
                        asset_meta={
                            "provider": ANIMATION_PROVIDER_VALUE,
                            "metadata": metadata,
                            "merged_model_url": merged_url,
                        },
                    )
                )
                if merged_url:
                    await self.character_repository.update(
                        character, model_url=merged_url
                    )
                finished = await self.repository.finish(
                    locked.id,
                    GenerationStatus.COMPLETED,
                    animation_id=animation.id,
                    result=output,
                    duration_ms=duration_ms,
                )
            if not finished:
                await self.uow.rollback()
                return await self.repository.find_by_id(locked.id)
            await self.uow.commit()
        except Exception as exc:
            await self.uow.rollback()
            logger.exception("Failed to apply result for generation %s", locked.id)
            return await self.lifecycle.fail_generation(
                locked.id,
                str(exc) or "Generation result could not be saved",
            )
        return await self.repository.find_by_id(generation.id)

    async def sync_provider_status(
        self, generation_id: UUID, remote: ProviderJobStatus
    ) -> Generation | None:
        generation = await self.repository.find_by_id(generation_id)
        if generation is None:
            return None
        if generation.status not in (
            GenerationStatus.QUEUED,
            GenerationStatus.PROCESSING,
        ):
            return generation
        if remote.status == "in_queue":
            await self.repository.mark_queued_on_gpu(generation.id)
            await self.uow.commit()
            return await self.repository.find_by_id(generation.id)
        if remote.status == "in_progress":
            await self.repository.mark_processing(generation.id, remote.progress)
            await self.uow.commit()
            return await self.repository.find_by_id(generation.id)
        if remote.status == "completed":
            return await self._complete(generation, remote.output or {})
        failure_status = _PROVIDER_FAILURE_STATUS.get(remote.status)
        if failure_status is not None:
            return await self.lifecycle.fail_generation(
                generation.id,
                remote.error or f"Generation {remote.status}",
                failure_status,
            )
        return generation

    async def sync_job(self, job_id: str) -> Generation | None:
        generation = await self.repository.find_by_runpod_job_id(job_id)
        if generation is None:
            return None
        remote = await self.generation_provider.status(job_id)
        return await self.sync_provider_status(generation.id, remote)
