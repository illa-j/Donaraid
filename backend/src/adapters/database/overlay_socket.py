from uuid import UUID

from adapters.database.database_manager import DatabaseManager
from adapters.database.database_session import session_scope
from adapters.database.repositories import (
    AnimationRepository,
    CharacterRepository,
    LiveChannelRepository,
    OverlayActionRepository,
    OverlayRepository,
)
from domain.entities import Animation, Character, Overlay, OverlayAction
from domain.services import OverlayActionService, OverlayService
from ports.services import OverlaySocketBackendInterface


class SessionOverlaySocketBackend(OverlaySocketBackendInterface):
    """Opens a short database session per WebSocket operation."""

    async def load_public(
        self, token: str
    ) -> tuple[Overlay, Character, list[Animation]]:
        async with session_scope() as session:
            db = DatabaseManager(session)
            service = OverlayService(
                OverlayRepository(db),
                CharacterRepository(db),
                AnimationRepository(db),
                LiveChannelRepository(db),
                db,
            )
            return await service.get_public(token)

    async def next_action(self, overlay_id: UUID) -> OverlayAction | None:
        async with session_scope() as session:
            db = DatabaseManager(session)
            service = OverlayActionService(OverlayActionRepository(db), db)
            return await service.next_action(overlay_id)

    async def acknowledge(self, overlay_id: UUID, action_id: UUID) -> bool:
        async with session_scope() as session:
            db = DatabaseManager(session)
            service = OverlayActionService(OverlayActionRepository(db), db)
            return await service.acknowledge(overlay_id, action_id)
