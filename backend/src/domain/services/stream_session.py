from uuid import UUID

from domain.entities import StreamSession
from domain.exceptions import NotFoundError
from domain.services.owned import UserOwnedService
from ports.repositories import (
    CharacterRepositoryInterface,
    LiveChannelRepositoryInterface,
    OverlayRepositoryInterface,
    StreamSessionRepositoryInterface,
    UnitOfWorkInterface,
)
from ports.services import StreamSessionServiceInterface


class StreamSessionService(
    UserOwnedService[StreamSession], StreamSessionServiceInterface
):
    repository: StreamSessionRepositoryInterface

    def __init__(
        self,
        repository: StreamSessionRepositoryInterface,
        channel_repository: LiveChannelRepositoryInterface,
        overlay_repository: OverlayRepositoryInterface,
        character_repository: CharacterRepositoryInterface,
        uow: UnitOfWorkInterface,
    ) -> None:
        super().__init__(repository, uow)
        self.channel_repository = channel_repository
        self.overlay_repository = overlay_repository
        self.character_repository = character_repository

    async def _validate_links(
        self,
        user_id: UUID,
        channel_id: UUID,
        overlay_id: UUID,
        character_id: UUID,
    ) -> None:
        channel = await self.channel_repository.find_by_id_for_user(
            channel_id, user_id
        )
        if channel is None:
            raise NotFoundError("Live channel not found")
        overlay = await self.overlay_repository.find_by_id_for_user(
            overlay_id, user_id
        )
        if overlay is None:
            raise NotFoundError("Overlay not found")
        character = await self.character_repository.find_by_id_for_user(
            character_id, user_id
        )
        if character is None:
            raise NotFoundError("Character not found")

    async def validate_create(self, entity: StreamSession) -> None:
        await self._validate_links(
            entity.user_id,
            entity.channel_id,
            entity.overlay_id,
            entity.character_id,
        )

    async def validate_update(
        self, entity: StreamSession, fields: dict[str, object]
    ) -> None:
        link_fields = {"channel_id", "overlay_id", "character_id"}
        if not link_fields & fields.keys():
            return
        await self._validate_links(
            entity.user_id,
            fields.get("channel_id", entity.channel_id),  # type: ignore[arg-type]
            fields.get("overlay_id", entity.overlay_id),  # type: ignore[arg-type]
            fields.get("character_id", entity.character_id),  # type: ignore[arg-type]
        )
