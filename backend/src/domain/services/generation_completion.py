import logging
from uuid import UUID, uuid7

from domain.constants.generation import (
    ACTIVE_GENERATION_STATUSES,
    ANIMATION_PROVIDER_VALUE,
)
from domain.entities import (
    Animation,
    Character,
    Generation,
    GenerationResultUpload,
    StoredObject,
)
from domain.enums import GenerationStatus, GenerationType
from domain.exceptions import (
    ConflictError,
    NotFoundError,
    ServiceUnavailableError,
    StorageError,
    UnauthorizedError,
    ValidationError,
)
from domain.policies.generation import GenerationRuntimePolicy
from domain.policies.generation_artifacts import GENERATION_ARTIFACTS
from domain.services.generation_lifecycle import GenerationLifecycleService
from domain.validators.generation import name_from_prompt
from domain.validators.generation_artifacts import validate_result_upload_files
from domain.validators.generation_results import (
    optional_dict,
    optional_int,
    optional_list,
)
from ports.repositories import (
    AnimationRepositoryInterface,
    CharacterRepositoryInterface,
    GenerationRepositoryInterface,
    UnitOfWorkInterface,
)
from ports.services import (
    GenerationResultSignerInterface,
    ObjectStorageInterface,
)

logger = logging.getLogger(__name__)


class GenerationCompletionService:
    def __init__(
        self,
        repository: GenerationRepositoryInterface,
        character_repository: CharacterRepositoryInterface,
        animation_repository: AnimationRepositoryInterface,
        lifecycle: GenerationLifecycleService,
        uow: UnitOfWorkInterface,
        *,
        storage: ObjectStorageInterface | None = None,
        result_signer: GenerationResultSignerInterface | None = None,
        runtime_policy: GenerationRuntimePolicy | None = None,
    ) -> None:
        self.repository = repository
        self.character_repository = character_repository
        self.animation_repository = animation_repository
        self.lifecycle = lifecycle
        self.uow = uow
        self.storage = storage
        self.result_signer = result_signer
        self.runtime_policy = runtime_policy or GenerationRuntimePolicy()

    def verify_result_token(self, generation_id: UUID, token: str) -> bool:
        if self.result_signer is None:
            return False
        return self.result_signer.verify_token(token, generation_id)

    async def _persist_uploaded_result(
        self,
        generation_id: UUID,
        generation_type: GenerationType,
        stored: dict[str, StoredObject],
        meta: dict[str, object],
    ) -> Generation | None:
        locked = await self.repository.find_by_id(generation_id, for_update=True)
        if locked is None:
            await self.uow.rollback()
            return None
        if locked.status is GenerationStatus.COMPLETED:
            await self.uow.rollback()
            return locked
        if locked.status not in ACTIVE_GENERATION_STATUSES:
            await self.uow.rollback()
            raise ConflictError("Generation is no longer active")
        prefix = f"generations/{generation_id}/"
        try:
            if generation_type is GenerationType.CHARACTER:
                model_name = next(
                    (
                        name
                        for name in ("model_glb", "rigged_glb", "static_glb")
                        if name in stored
                    ),
                    None,
                )
                if model_name is None:
                    raise ValidationError("files", "Character result has no GLB file")
                model = stored[model_name]
                rigged = stored.get("rigged_glb")
                preview = stored.get("preview_png")
                fbx = stored.get("rigged_fbx")
                rig = optional_dict(meta.get("rig"))
                clips = optional_list(meta.get("clips"))
                metadata = optional_dict(meta.get("metadata"))
                duration_ms = optional_int(meta.get("duration_ms"))
                character = await self.character_repository.create(
                    Character(
                        id=uuid7(),
                        user_id=locked.user_id,
                        name=name_from_prompt(locked.prompt, "New character"),
                        description=locked.prompt,
                        model_url=model.public_url,
                        preview_url=preview.public_url if preview else None,
                        rig_fbx_url=fbx.public_url if fbx else None,
                        rigged_model_url=rigged.public_url if rigged else None,
                        is_rigged=bool(rig.get("ok")) and rigged is not None,
                        asset_meta={
                            "provider": locked.provider,
                            "clips": clips,
                            "rig": rig,
                            "model_key": model.key,
                            "preview_key": preview.key if preview else None,
                            "rigged_model_key": rigged.key if rigged else None,
                            "rig_fbx_key": fbx.key if fbx else None,
                            "static_model_key": (
                                stored["static_glb"].key
                                if "static_glb" in stored
                                else None
                            ),
                        },
                    )
                )
                result: dict[str, object] = {
                    "model_glb_url": model.public_url,
                    "static_glb_url": (
                        stored["static_glb"].public_url
                        if "static_glb" in stored
                        else None
                    ),
                    "rigged_glb_url": rigged.public_url if rigged else None,
                    "rigged_fbx_url": fbx.public_url if fbx else None,
                    "preview_url": preview.public_url if preview else None,
                    "clips": clips,
                    "rig": rig,
                    "duration_ms": duration_ms,
                    "metadata": metadata,
                }
                finished = await self.repository.finish(
                    locked.id,
                    GenerationStatus.COMPLETED,
                    character_id=character.id,
                    result=result,
                    duration_ms=duration_ms,
                )
            else:
                if locked.character_id is None:
                    raise ValidationError("character_id", "Animation has no character")
                character = await self.character_repository.get_by_id(
                    locked.character_id
                )
                if character is None:
                    raise NotFoundError("Character not found")
                model = stored.get("model_glb")
                clip = stored.get("clip_glb")
                primary = clip or model
                if primary is None:
                    raise ValidationError("files", "Animation result has no GLB file")
                metadata = optional_dict(meta.get("metadata"))
                clips = optional_list(meta.get("clips"))
                duration_ms = optional_int(
                    meta.get("duration_ms") or metadata.get("duration_ms")
                )
                animation = await self.animation_repository.create(
                    Animation(
                        id=uuid7(),
                        character_id=character.id,
                        name=locked.clip_name or "Animation",
                        description=locked.prompt,
                        file_url=primary.public_url,
                        duration_ms=duration_ms,
                        clip_name=locked.clip_name,
                        is_loop=bool(locked.is_loop),
                        asset_meta={
                            "provider": ANIMATION_PROVIDER_VALUE,
                            "metadata": metadata,
                            "merged_model_url": model.public_url if model else None,
                            "file_key": primary.key,
                            "merged_model_key": model.key if model else None,
                        },
                    )
                )
                if model is not None:
                    merged_meta = dict(character.asset_meta or {})
                    merged_meta["model_key"] = model.key
                    if clips is not None:
                        merged_meta["clips"] = clips
                    await self.character_repository.update(
                        character,
                        model_url=model.public_url,
                        asset_meta=merged_meta,
                    )
                result = {
                    "model_glb_url": model.public_url if model else None,
                    "clip_glb_url": clip.public_url if clip else None,
                    "clips": clips,
                    "duration_ms": duration_ms,
                    "metadata": metadata,
                }
                finished = await self.repository.finish(
                    locked.id,
                    GenerationStatus.COMPLETED,
                    animation_id=animation.id,
                    result=result,
                    duration_ms=duration_ms,
                )
            if not finished:
                await self.uow.rollback()
                if self.storage is not None:
                    await self.storage.delete_prefix(prefix)
                return await self.repository.find_by_id(locked.id)
            await self.uow.commit()
        except ValidationError, NotFoundError:
            await self.uow.rollback()
            if self.storage is not None:
                await self.storage.delete_prefix(prefix)
            raise
        except Exception:
            await self.uow.rollback()
            if self.storage is not None:
                try:
                    await self.storage.delete_prefix(prefix)
                except StorageError:
                    logger.warning("Failed to clean up result prefix %s", prefix)
            raise
        return await self.repository.find_by_id(generation_id)

    async def complete_result_upload(
        self, generation_id: UUID, token: str, upload: GenerationResultUpload
    ) -> Generation:
        if not self.verify_result_token(generation_id, token):
            raise UnauthorizedError("Invalid result upload token")
        generation = await self.repository.find_by_id(generation_id)
        if generation is None:
            raise NotFoundError("Generation not found")
        if generation.status is GenerationStatus.COMPLETED:
            return generation
        if generation.status not in ACTIVE_GENERATION_STATUSES:
            raise ConflictError("Generation is no longer active")
        validated = validate_result_upload_files(
            generation.type,
            upload.files,
            max_file_bytes=self.runtime_policy.max_result_file_bytes,
            max_total_bytes=self.runtime_policy.max_result_total_bytes,
        )
        if self.storage is None:
            raise ServiceUnavailableError("Object storage is not configured")
        prefix = f"generations/{generation_id}/"
        stored: dict[str, StoredObject] = {}
        try:
            for name, data in validated.items():
                spec = GENERATION_ARTIFACTS[name]
                stored[name] = await self.storage.put_bytes(
                    f"{prefix}{spec.filename}",
                    data,
                    content_type=spec.content_type,
                )
        except Exception:
            try:
                await self.storage.delete_prefix(prefix)
            except StorageError:
                logger.warning("Failed to clean up result prefix %s", prefix)
            raise
        try:
            result = await self._persist_uploaded_result(
                generation_id, generation.type, stored, upload.meta
            )
        except (ValidationError, NotFoundError) as exc:
            await self.lifecycle.fail_generation(generation.id, str(exc))
            raise
        if result is None:
            raise NotFoundError("Generation not found")
        return result
