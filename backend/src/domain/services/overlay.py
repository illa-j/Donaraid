from datetime import UTC, datetime
from uuid import UUID

from domain.entities import Animation, Character, Overlay
from domain.exceptions import NotFoundError
from domain.security import TokenManager
from domain.services import UserOwnedService
from ports.repositories import (
    AnimationRepositoryInterface,
    CharacterRepositoryInterface,
    LiveChannelRepositoryInterface,
    OverlayRepositoryInterface,
    UnitOfWorkInterface,
)
from ports.services import OverlayServiceInterface


class OverlayService(UserOwnedService[Overlay], OverlayServiceInterface):
    repository: OverlayRepositoryInterface

    def __init__(
        self,
        repository: OverlayRepositoryInterface,
        character_repository: CharacterRepositoryInterface,
        animation_repository: AnimationRepositoryInterface,
        live_channel_repository: LiveChannelRepositoryInterface,
        uow: UnitOfWorkInterface,
    ) -> None:
        super().__init__(repository, uow)
        self.character_repository = character_repository
        self.animation_repository = animation_repository
        self.live_channel_repository = live_channel_repository

    async def _validate_links(
        self,
        user_id: UUID,
        character_id: UUID,
        channel_id: UUID,
    ) -> None:
        character = await self.character_repository.find_by_id_for_user(
            character_id, user_id
        )
        if character is None:
            raise NotFoundError("Character not found")
        channel = await self.live_channel_repository.find_by_id_for_user(
            channel_id, user_id
        )
        if channel is None or not channel.is_active:
            raise NotFoundError("Live channel not found")

    async def validate_create(self, entity: Overlay) -> None:
        await self._validate_links(
            entity.user_id,
            entity.character_id,
            entity.channel_id,
        )

    async def validate_update(self, entity: Overlay, fields: dict[str, object]) -> None:
        if not {"character_id", "channel_id"} & fields.keys():
            return
        await self._validate_links(
            entity.user_id,
            fields.get("character_id", entity.character_id),  # type: ignore[arg-type]
            fields.get("channel_id", entity.channel_id),  # type: ignore[arg-type]
        )

    async def create(self, entity: Overlay) -> Overlay:
        raw_token = TokenManager.generate_secure_token()
        entity.ingest_token = raw_token
        entity.ingest_token_hash = TokenManager.hash_token(raw_token)
        entity.ingest_token_created_at = datetime.now(UTC)
        created = await super().create(entity)
        created.ingest_token = raw_token
        return created

    async def rotate_ingest_token(self, user_id: UUID, overlay_id: UUID) -> Overlay:
        overlay = await self.get_for_user(user_id, overlay_id)
        raw_token = TokenManager.generate_secure_token()
        now = datetime.now(UTC)
        try:
            updated = await self.repository.update(
                overlay,
                ingest_token_hash=TokenManager.hash_token(raw_token),
                ingest_token_created_at=now,
                ingest_token_last_used_at=None,
            )
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
        updated.ingest_token = raw_token
        return updated

    async def get_public(
        self, token: str
    ) -> tuple[Overlay, Character, list[Animation]]:
        overlay = await self.repository.find_by_token(token)
        if overlay is None or not overlay.is_active:
            raise NotFoundError("Overlay not found")
        character = await self.character_repository.get_by_id(overlay.character_id)
        if character is None:
            raise NotFoundError("Character not found")
        animations = await self.animation_repository.list_by_character(character.id)
        return overlay, character, animations
