import base64
import logging
from uuid import UUID

from domain.entities import Character, Generation
from domain.enums import GenerationProvider, GenerationStatus, GenerationType
from domain.exceptions import (
    GenerationInputExpiredError,
    ValidationError,
)
from domain.policies.generation import (
    DEFAULT_GENERATION_POLICY,
    GenerationPolicy,
    GenerationRuntimePolicy,
)
from domain.services.generation_lifecycle import GenerationLifecycleService
from ports.repositories import (
    CharacterRepositoryInterface,
    GenerationRepositoryInterface,
    UnitOfWorkInterface,
)
from ports.services import (
    GenerationInputBufferInterface,
    GenerationProviderInterface,
    GenerationResultSignerInterface,
    ObjectStorageInterface,
)

logger = logging.getLogger(__name__)


class GenerationDispatchService:
    def __init__(
        self,
        repository: GenerationRepositoryInterface,
        character_repository: CharacterRepositoryInterface,
        generation_provider: GenerationProviderInterface,
        lifecycle: GenerationLifecycleService,
        uow: UnitOfWorkInterface,
        policy: GenerationPolicy | None = None,
        *,
        input_buffer: GenerationInputBufferInterface | None = None,
        storage: ObjectStorageInterface | None = None,
        result_signer: GenerationResultSignerInterface | None = None,
        runtime_policy: GenerationRuntimePolicy | None = None,
    ) -> None:
        self.repository = repository
        self.character_repository = character_repository
        self.generation_provider = generation_provider
        self.lifecycle = lifecycle
        self.uow = uow
        self.policy = policy or DEFAULT_GENERATION_POLICY
        self.input_buffer = input_buffer
        self.storage = storage
        self.result_signer = result_signer
        self.runtime_policy = runtime_policy or GenerationRuntimePolicy()

    def _issue_result_token(self, generation_id: UUID) -> str:
        if self.result_signer is None:
            raise ValidationError(
                "result_upload", "Result upload signing is not configured"
            )
        return self.result_signer.create_token(generation_id)

    def _result_upload_url(self, generation_id: UUID) -> str:
        base = self.runtime_policy.result_upload_base_url.rstrip("/")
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
        if len(data) > self.runtime_policy.max_inline_asset_bytes:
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
            if generation.provider != GenerationProvider.HUNYUAN.value:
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
