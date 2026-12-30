import secrets
from uuid import UUID

from domain.entities import Generation
from domain.enums import GenerationStatus
from domain.exceptions import NotFoundError, ValidationError
from domain.services import UserOwnedService
from ports.repositories import (
    AnimationRepositoryInterface,
    CharacterRepositoryInterface,
    GenerationRepositoryInterface,
    UnitOfWorkInterface,
)
from ports.services import GenerationServiceInterface


class GenerationService(UserOwnedService[Generation], GenerationServiceInterface):
    repository: GenerationRepositoryInterface

    def __init__(
        self,
        repository: GenerationRepositoryInterface,
        character_repository: CharacterRepositoryInterface,
        animation_repository: AnimationRepositoryInterface,
        uow: UnitOfWorkInterface,
    ) -> None:
        super().__init__(repository, uow)
        self.character_repository = character_repository
        self.animation_repository = animation_repository

    async def _validate_links(
        self,
        user_id: UUID,
        character_id: UUID | None,
        animation_id: UUID | None,
    ) -> None:
        if character_id is not None:
            character = await self.character_repository.find_by_id_for_user(
                character_id, user_id
            )
            if character is None:
                raise NotFoundError("Character not found")
        if animation_id is not None:
            animation = await self.animation_repository.find_by_id_for_user(
                animation_id, user_id
            )
            if animation is None:
                raise NotFoundError("Animation not found")
            if character_id is not None and animation.character_id != character_id:
                raise ValidationError(
                    "animation_id",
                    "Animation does not belong to the selected character",
                )

    async def validate_create(self, entity: Generation) -> None:
        await self._validate_links(
            entity.user_id, entity.character_id, entity.animation_id
        )

    async def validate_user_create(self, user_id: UUID, entity: Generation) -> None:
        # These fields are owned by the service, never by the caller.
        entity.status = GenerationStatus.PENDING
        entity.credits_spent = 0
        entity.runpod_job_id = None
        entity.runpod_endpoint_id = None
        entity.error = None
        entity.completed_at = None
        entity.seed = secrets.randbits(63)
        await super().validate_user_create(user_id, entity)

    async def validate_update(
        self, entity: Generation, fields: dict[str, object]
    ) -> None:
        if "character_id" not in fields and "animation_id" not in fields:
            return
        character_id = fields.get("character_id", entity.character_id)
        animation_id = fields.get("animation_id", entity.animation_id)
        await self._validate_links(
            entity.user_id,
            character_id,  # type: ignore[arg-type]
            animation_id,  # type: ignore[arg-type]
        )
