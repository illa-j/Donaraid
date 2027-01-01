import logging
from uuid import UUID, uuid7

from domain.constants.generation import (
    ACTIVE_GENERATION_STATUSES,
    ANIMATION_PROVIDER_VALUE,
    PROVIDER_FAILURE_STATUSES,
)
from domain.entities import (
    Animation,
    Character,
    Generation,
    ProviderJobStatus,
)
from domain.enums import GenerationStatus, GenerationType
from domain.exceptions import NotFoundError, ValidationError
from domain.services.generation_lifecycle import GenerationLifecycleService
from domain.validators.generation import name_from_prompt
from domain.validators.generation_results import (
    optional_dict,
    optional_int,
    optional_url,
)
from ports.repositories import (
    AnimationRepositoryInterface,
    CharacterRepositoryInterface,
    GenerationRepositoryInterface,
    UnitOfWorkInterface,
)
from ports.services import GenerationProviderInterface

logger = logging.getLogger(__name__)


class GenerationStatusSyncService:
    def __init__(
        self,
        repository: GenerationRepositoryInterface,
        character_repository: CharacterRepositoryInterface,
        animation_repository: AnimationRepositoryInterface,
        generation_provider: GenerationProviderInterface,
        lifecycle: GenerationLifecycleService,
        uow: UnitOfWorkInterface,
    ) -> None:
        self.repository = repository
        self.character_repository = character_repository
        self.animation_repository = animation_repository
        self.generation_provider = generation_provider
        self.lifecycle = lifecycle
        self.uow = uow

    async def _complete(
        self, generation: Generation, output: dict[str, object]
    ) -> Generation | None:
        """Legacy provider-output completion for in-flight old worker jobs."""
        locked = await self.repository.find_by_id(generation.id, for_update=True)
        if locked is None or locked.status not in ACTIVE_GENERATION_STATUSES:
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
                rig = optional_dict(output.get("rig"))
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
                metadata = optional_dict(output.get("metadata"))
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
        failure_status = PROVIDER_FAILURE_STATUSES.get(remote.status)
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
