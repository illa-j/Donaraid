from uuid import UUID

from domain.entities import LiveTrigger, normalize_event_key
from domain.exceptions import NotFoundError, ValidationError
from domain.services import UserOwnedService
from ports.repositories import (
    AnimationRepositoryInterface,
    CharacterRepositoryInterface,
    LiveTriggerRepositoryInterface,
    UnitOfWorkInterface,
)
from ports.services import LiveTriggerServiceInterface


class LiveTriggerService(UserOwnedService[LiveTrigger], LiveTriggerServiceInterface):
    repository: LiveTriggerRepositoryInterface

    def __init__(
        self,
        repository: LiveTriggerRepositoryInterface,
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
        character_id: UUID,
        animation_id: UUID | None,
        line: str | None,
    ) -> None:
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
            if animation.character_id != character_id:
                raise ValidationError(
                    "animation_id",
                    "Animation does not belong to the selected character",
                )
        if animation_id is None and line is None:
            raise ValidationError(
                "animation_id",
                "Either animation_id or line must be provided",
            )

    async def validate_create(self, entity: LiveTrigger) -> None:
        entity.event_key = normalize_event_key(entity.event_key)
        if not entity.event_key:
            raise ValidationError("event_key", "Event key cannot be empty")
        await self._validate_links(
            entity.user_id,
            entity.character_id,
            entity.animation_id,
            entity.line,
        )

    async def validate_update(
        self, entity: LiveTrigger, fields: dict[str, object]
    ) -> None:
        if "event_key" in fields and isinstance(fields["event_key"], str):
            normalized = normalize_event_key(fields["event_key"])
            if not normalized:
                raise ValidationError("event_key", "Event key cannot be empty")
            fields["event_key"] = normalized
        if not {"character_id", "animation_id", "line"} & fields.keys():
            return
        character_id = fields.get("character_id", entity.character_id)
        animation_id = fields.get("animation_id", entity.animation_id)
        line = fields.get("line", entity.line)
        await self._validate_links(
            entity.user_id,
            character_id,  # type: ignore[arg-type]
            animation_id,  # type: ignore[arg-type]
            line,  # type: ignore[arg-type]
        )
