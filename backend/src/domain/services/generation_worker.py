import base64
import json
import logging
from dataclasses import dataclass
from uuid import UUID, uuid7

from domain.entities import (
    Animation,
    Character,
    Generation,
    GenerationResultUpload,
)
from domain.enums import GenerationStatus, GenerationType
from domain.exceptions import (
    ConflictError,
    GenerationInputExpiredError,
    NotFoundError,
    ServiceUnavailableError,
    StorageError,
    UnauthorizedError,
    ValidationError,
)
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
    GenerationInputBufferInterface,
    GenerationProviderInterface,
    GenerationResultSignerInterface,
    ObjectStorageInterface,
    ProviderJobStatus,
    StoredObject,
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
DEFAULT_RESULT_UPLOAD_BASE_URL = "http://localhost:8000"
DEFAULT_MAX_INLINE_ASSET_BYTES = 25 * 1024 * 1024
DEFAULT_MAX_RESULT_FILE_BYTES = 50 * 1024 * 1024
DEFAULT_MAX_RESULT_TOTAL_BYTES = 100 * 1024 * 1024


@dataclass(frozen=True)
class _ArtifactSpec:
    filename: str
    content_type: str
    kind: str


_ARTIFACTS: dict[str, _ArtifactSpec] = {
    "static_glb": _ArtifactSpec("static.glb", "model/gltf-binary", "glb"),
    "preview_png": _ArtifactSpec("preview.png", "image/png", "image"),
    "rigged_glb": _ArtifactSpec("rigged.glb", "model/gltf-binary", "glb"),
    "rigged_fbx": _ArtifactSpec("rigged.fbx", "application/octet-stream", "fbx"),
    "model_glb": _ArtifactSpec("model.glb", "model/gltf-binary", "glb"),
    "clip_glb": _ArtifactSpec("clip.glb", "model/gltf-binary", "glb"),
    "metadata_json": _ArtifactSpec("metadata.json", "application/json", "json"),
}
_CHARACTER_ARTIFACTS = frozenset(
    {
        "static_glb",
        "preview_png",
        "rigged_glb",
        "rigged_fbx",
        "model_glb",
        "metadata_json",
    }
)
_ANIMATION_ARTIFACTS = frozenset({"model_glb", "clip_glb", "metadata_json"})


def _validate_artifact_bytes(name: str, data: bytes) -> None:
    spec = _ARTIFACTS.get(name)
    if spec is None:
        raise ValidationError("files", f"Unsupported result artifact: {name}")
    if not data:
        raise ValidationError("files", f"Result artifact {name} is empty")
    if spec.kind == "glb" and not data.startswith(b"glTF"):
        raise ValidationError("files", f"Result artifact {name} is not a GLB file")
    if spec.kind == "fbx" and not (
        data.startswith(b"Kaydara FBX Binary") or data.startswith(b"; FBX")
    ):
        raise ValidationError("files", f"Result artifact {name} is not an FBX file")
    if spec.kind == "image" and not (
        data.startswith(b"\x89PNG\r\n\x1a\n")
        or data.startswith(b"\xff\xd8\xff")
        or (data.startswith(b"RIFF") and data[8:12] == b"WEBP")
    ):
        raise ValidationError(
            "files", f"Result artifact {name} is not a supported image"
        )
    if spec.kind == "json":
        try:
            parsed = json.loads(data.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise ValidationError(
                "files", f"Result artifact {name} is not valid JSON"
            ) from exc
        if not isinstance(parsed, dict):
            raise ValidationError(
                "files", f"Result artifact {name} must be a JSON object"
            )


class GenerationWorkerService:
    def __init__(
        self,
        repository: GenerationRepositoryInterface,
        character_repository: CharacterRepositoryInterface,
        animation_repository: AnimationRepositoryInterface,
        generation_provider: GenerationProviderInterface,
        lifecycle: GenerationLifecycleService,
        uow: UnitOfWorkInterface,
        policy: GenerationPolicy | None = None,
        *,
        input_buffer: GenerationInputBufferInterface | None = None,
        storage: ObjectStorageInterface | None = None,
        result_signer: GenerationResultSignerInterface | None = None,
        result_upload_base_url: str = DEFAULT_RESULT_UPLOAD_BASE_URL,
        max_inline_asset_bytes: int = DEFAULT_MAX_INLINE_ASSET_BYTES,
        max_result_file_bytes: int = DEFAULT_MAX_RESULT_FILE_BYTES,
        max_result_total_bytes: int = DEFAULT_MAX_RESULT_TOTAL_BYTES,
    ) -> None:
        self.repository = repository
        self.character_repository = character_repository
        self.animation_repository = animation_repository
        self.generation_provider = generation_provider
        self.lifecycle = lifecycle
        self.uow = uow
        self.policy = policy or DEFAULT_GENERATION_POLICY
        self.input_buffer = input_buffer
        self.storage = storage
        self.result_signer = result_signer
        self.result_upload_base_url = result_upload_base_url
        self.max_inline_asset_bytes = max_inline_asset_bytes
        self.max_result_file_bytes = max_result_file_bytes
        self.max_result_total_bytes = max_result_total_bytes

    def _issue_result_token(self, generation_id: UUID) -> str:
        if self.result_signer is None:
            raise ValidationError(
                "result_upload", "Result upload signing is not configured"
            )
        return self.result_signer.create_token(generation_id)

    def _result_upload_url(self, generation_id: UUID) -> str:
        base = self.result_upload_base_url.rstrip("/")
        return f"{base}/api/v1/internal/generations/{generation_id}/result"

    async def _load_character_asset(
        self,
        character: Character,
        meta_keys: tuple[str, ...],
        url_value: str | None,
    ) -> bytes:
        if self.storage is None:
            raise ValidationError("character_id", "Object storage is not configured")
        asset_meta = character.asset_meta or {}
        key: object = None
        for meta_key in meta_keys:
            candidate = asset_meta.get(meta_key)
            if isinstance(candidate, str) and candidate.strip():
                key = candidate
                break
        if not isinstance(key, str) or not key.strip():
            key = self.storage.key_from_url(url_value) if url_value else None
        if not isinstance(key, str) or not key.strip():
            raise ValidationError(
                "character_id", "Character is missing stored model files"
            )
        data = await self.storage.get_bytes(key)
        if len(data) > self.max_inline_asset_bytes:
            raise ValidationError(
                "character_id", "Character model file is too large to attach"
            )
        return data

    async def _build_task_payload(
        self, generation: Generation
    ) -> tuple[str, dict[str, object]]:
        base: dict[str, object] = {
            "generation_id": str(generation.id),
            "prompt": generation.prompt,
            "seed": generation.seed or 0,
            "result_upload_url": self._result_upload_url(generation.id),
            "result_upload_token": self._issue_result_token(generation.id),
        }
        if generation.type is GenerationType.CHARACTER:
            if generation.provider != "hunyuan":
                raise ValidationError("provider", "Unsupported character provider")
            if self.input_buffer is None:
                raise ValidationError(
                    "input_image", "Generation input buffer is not configured"
                )
            image = await self.input_buffer.load(generation.id)
            if image is None:
                raise GenerationInputExpiredError()
            return (
                "character_generate",
                {
                    **base,
                    "input_image_base64": image.image_base64,
                    "image_mime": image.image_mime,
                    "generate_rig": True,
                    "idle": {
                        "enabled": True,
                        "prompt": self.policy.idle_prompt,
                        "loop": True,
                    },
                },
            )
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
        glb_bytes = await self._load_character_asset(
            character,
            ("model_key", "rigged_model_key"),
            character.rigged_model_url,
        )
        fbx_bytes = await self._load_character_asset(
            character, ("rig_fbx_key",), character.rig_fbx_url
        )
        return (
            "animation_generate",
            {
                **base,
                "duration": generation.duration_seconds,
                "clip_name": generation.clip_name,
                "loop": bool(generation.is_loop),
                "character_id": str(character.id),
                "character_glb_base64": base64.b64encode(glb_bytes).decode("ascii"),
                "character_fbx_base64": base64.b64encode(fbx_bytes).decode("ascii"),
            },
        )

    async def _delete_input(self, generation: Generation) -> None:
        if (
            self.input_buffer is not None
            and generation.type is GenerationType.CHARACTER
        ):
            await self.input_buffer.delete(generation.id)

    async def dispatch_generation(self, generation_id: UUID) -> Generation | None:
        generation = await self.repository.find_by_id(generation_id)
        if generation is None or generation.status is not GenerationStatus.PENDING:
            return generation
        try:
            task, payload = await self._build_task_payload(generation)
        except GenerationInputExpiredError as exc:
            await self.uow.rollback()
            await self._delete_input(generation)
            return await self.lifecycle.fail_generation(
                generation.id,
                exc.message,
                GenerationStatus.TIMED_OUT,
            )
        except Exception as exc:
            await self.uow.rollback()
            logger.exception("Failed to build payload for generation %s", generation_id)
            await self._delete_input(generation)
            return await self.lifecycle.fail_generation(
                generation.id, str(exc) or "Failed to prepare generation job"
            )
        if not await self.repository.claim_for_submit(generation_id):
            await self.uow.rollback()
            return await self.repository.find_by_id(generation_id)
        await self.uow.commit()
        try:
            job_id = await self.generation_provider.submit(task, payload)
            if not await self.repository.set_submitted(
                generation.id,
                job_id,
                self.policy.runpod_endpoint_id or None,
            ):
                raise RuntimeError("Generation is no longer queued for submit")
            await self.repository.mark_stage(generation.id, "submitted")
            await self.uow.commit()
        except Exception as exc:
            await self.uow.rollback()
            logger.exception("Failed to dispatch generation %s", generation_id)
            await self._delete_input(generation)
            return await self.lifecycle.fail_generation(
                generation.id, str(exc) or "Failed to submit generation job"
            )
        await self._delete_input(generation)
        return await self.repository.find_by_id(generation_id)

    def verify_result_token(self, generation_id: UUID, token: str) -> bool:
        if self.result_signer is None:
            return False
        return self.result_signer.verify_token(token, generation_id)

    def _validate_result_upload(
        self, generation: Generation, upload: GenerationResultUpload
    ) -> dict[str, bytes]:
        allowed = (
            _CHARACTER_ARTIFACTS
            if generation.type is GenerationType.CHARACTER
            else _ANIMATION_ARTIFACTS
        )
        total = 0
        validated: dict[str, bytes] = {}
        for name, data in upload.files.items():
            if name not in allowed:
                raise ValidationError(
                    "files", f"Artifact {name} is not allowed for this generation"
                )
            if len(data) > self.max_result_file_bytes:
                raise ValidationError("files", f"Artifact {name} is too large")
            total += len(data)
            if total > self.max_result_total_bytes:
                raise ValidationError("files", "Generation result is too large")
            _validate_artifact_bytes(name, data)
            validated[name] = data
        if generation.type is GenerationType.CHARACTER:
            if not any(
                name in validated for name in ("model_glb", "rigged_glb", "static_glb")
            ):
                raise ValidationError("files", "Character result has no GLB file")
        elif not any(name in validated for name in ("model_glb", "clip_glb")):
            raise ValidationError("files", "Animation result has no GLB file")
        return validated

    @staticmethod
    def _meta_dict(meta: dict[str, object], key: str) -> dict[str, object]:
        value = meta.get(key)
        return value if isinstance(value, dict) else {}

    @staticmethod
    def _meta_list(meta: dict[str, object], key: str) -> list[object] | None:
        value = meta.get(key)
        return value if isinstance(value, list) else None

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
        if locked.status not in _ACTIVE_STATUSES:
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
                rig = self._meta_dict(meta, "rig")
                clips = self._meta_list(meta, "clips")
                metadata = self._meta_dict(meta, "metadata")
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
                metadata = self._meta_dict(meta, "metadata")
                clips = self._meta_list(meta, "clips")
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
        if generation.status not in _ACTIVE_STATUSES:
            raise ConflictError("Generation is no longer active")
        validated = self._validate_result_upload(generation, upload)
        if self.storage is None:
            raise ServiceUnavailableError("Object storage is not configured")
        prefix = f"generations/{generation_id}/"
        stored: dict[str, StoredObject] = {}
        try:
            for name, data in validated.items():
                spec = _ARTIFACTS[name]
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

    async def _complete(
        self, generation: Generation, output: dict[str, object]
    ) -> Generation | None:
        """Legacy provider-output completion for in-flight old worker jobs."""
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
