import logging
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid7

from domain.entities import (
    IncomingLiveEvent,
    LiveEvent,
    LiveEventIngestionResult,
    Overlay,
    OverlayAction,
    normalize_event_key,
)
from domain.enums import (
    LiveEventStatus,
    LiveEventType,
    LivePlatform,
    OverlayActionStatus,
)
from domain.exceptions import (
    DuplicateLiveEventError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
)
from domain.security import TokenManager
from domain.services import ReadOnlyCrudService
from ports.repositories import (
    LiveChannelRepositoryInterface,
    LiveEventRepositoryInterface,
    LiveExtensionConnectionRepositoryInterface,
    LiveTriggerRepositoryInterface,
    OverlayActionRepositoryInterface,
    OverlayRepositoryInterface,
    UnitOfWorkInterface,
)
from ports.services import (
    LiveEventServiceInterface,
    OverlayActionNotifierInterface,
)

logger = logging.getLogger(__name__)


class LiveEventService(ReadOnlyCrudService[LiveEvent], LiveEventServiceInterface):
    repository: LiveEventRepositoryInterface

    def __init__(
        self,
        repository: LiveEventRepositoryInterface,
        overlay_repository: OverlayRepositoryInterface,
        live_channel_repository: LiveChannelRepositoryInterface,
        live_trigger_repository: LiveTriggerRepositoryInterface,
        action_repository: OverlayActionRepositoryInterface,
        uow: UnitOfWorkInterface,
        notifier: OverlayActionNotifierInterface | None = None,
        live_extension_connection_repository: (
            LiveExtensionConnectionRepositoryInterface | None
        ) = None,
    ) -> None:
        super().__init__(repository, uow)
        self.overlay_repository = overlay_repository
        self.live_channel_repository = live_channel_repository
        self.live_trigger_repository = live_trigger_repository
        self.action_repository = action_repository
        self.notifier = notifier
        self.live_extension_connection_repository = live_extension_connection_repository

    async def ingest(
        self, ingest_token: str, incoming: IncomingLiveEvent
    ) -> LiveEventIngestionResult:
        token_hash = TokenManager.hash_token(ingest_token)
        overlay = await self.overlay_repository.find_by_ingest_token_hash(token_hash)
        connection = None
        connection_repository = self.live_extension_connection_repository
        if overlay is None and connection_repository is not None:
            candidate = await connection_repository.find_by_token_hash(token_hash)
            if candidate is not None and candidate.is_active:
                connection = candidate
                overlay = await self.overlay_repository.find_by_id_for_user(
                    candidate.overlay_id, candidate.user_id
                )
        if overlay is None:
            raise UnauthorizedError("Invalid ingest token")
        if not overlay.is_active:
            raise ForbiddenError("Overlay is inactive")
        channel = await self.live_channel_repository.find_by_id_for_user(
            overlay.channel_id, overlay.user_id
        )
        if channel is None or not channel.is_active:
            raise ForbiddenError("Live channel is inactive")
        result = await self._ingest(overlay, channel.platform, incoming)
        if connection is not None and connection_repository is not None:
            try:
                await connection_repository.update(
                    connection, last_used_at=datetime.now(UTC)
                )
                await self.uow.commit()
            except Exception:
                await self.uow.rollback()
                logger.warning(
                    "Failed to update live extension connection last_used_at",
                    exc_info=True,
                )
        return result

    async def ingest_for_overlay(
        self, user_id: UUID, overlay_id: UUID, incoming: IncomingLiveEvent
    ) -> LiveEventIngestionResult:
        overlay = await self.overlay_repository.find_by_id_for_user(overlay_id, user_id)
        if overlay is None:
            raise NotFoundError("Overlay not found")
        if not overlay.is_active:
            raise ForbiddenError("Overlay is inactive")
        channel = await self.live_channel_repository.find_by_id_for_user(
            overlay.channel_id, user_id
        )
        if channel is None or not channel.is_active:
            raise ForbiddenError("Live channel is inactive")
        return await self._ingest(overlay, channel.platform, incoming)

    async def _ingest(
        self,
        overlay: Overlay,
        platform: LivePlatform,
        incoming: IncomingLiveEvent,
    ) -> LiveEventIngestionResult:
        event_key = normalize_event_key(incoming.event_key)
        if not event_key:
            raise ValidationError("event_key", "Event key cannot be empty")
        if (incoming.amount is None) != (incoming.currency is None):
            raise ValidationError(
                "amount",
                "amount and currency must be provided together",
            )
        event_name = (incoming.event_name or "").strip() or event_key

        now = datetime.now(UTC)
        existing: LiveEvent | None = None
        if incoming.external_event_id is not None:
            existing = await self.repository.find_by_external_event_id(
                overlay.id, incoming.external_event_id
            )
        if existing is not None:
            try:
                await self._touch_overlay(overlay, now)
                await self.uow.commit()
            except Exception:
                await self.uow.rollback()
                raise
            return LiveEventIngestionResult(event=existing, duplicate=True)

        triggers = await self.live_trigger_repository.find_all_matching(
            overlay.user_id,
            overlay.character_id,
            platform,
            incoming.event_type,
            event_key,
        )
        event_id = uuid7()
        event = LiveEvent(
            id=event_id,
            overlay_id=overlay.id,
            platform=platform,
            event_type=incoming.event_type,
            external_event_id=incoming.external_event_id,
            event_key=event_key,
            event_name=event_name,
            actor_external_id=incoming.actor_external_id,
            actor_username=incoming.actor_username,
            actor_display_name=incoming.actor_display_name,
            quantity=incoming.quantity,
            coin_value=incoming.coin_value,
            amount=incoming.amount,
            currency=incoming.currency,
            status=(LiveEventStatus.QUEUED if triggers else LiveEventStatus.IGNORED),
            occurred_at=incoming.occurred_at,
            processed_at=now,
        )
        try:
            try:
                created_event = await self.repository.create(event)
            except DuplicateLiveEventError:
                await self.uow.rollback()
                if incoming.external_event_id is not None:
                    concurrent = await self.repository.find_by_external_event_id(
                        overlay.id, incoming.external_event_id
                    )
                    if concurrent is not None:
                        return LiveEventIngestionResult(
                            event=concurrent, duplicate=True
                        )
                raise

            actions_created = 0
            for trigger in triggers:
                expires_at = None
                if trigger.queue_ttl_seconds > 0:
                    expires_at = now + timedelta(seconds=trigger.queue_ttl_seconds)
                await self.action_repository.create(
                    OverlayAction(
                        id=uuid7(),
                        overlay_id=overlay.id,
                        event_id=created_event.id,
                        trigger_id=trigger.id,
                        animation_id=trigger.animation_id,
                        line=trigger.line,
                        priority=trigger.priority,
                        status=OverlayActionStatus.QUEUED,
                        expires_at=expires_at,
                    )
                )
                actions_created += 1
            await self._touch_overlay(overlay, now)
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise

        if actions_created > 0 and self.notifier is not None:
            try:
                await self.notifier.notify(overlay.id)
            except Exception:
                logger.warning(
                    "Failed to publish overlay action notification overlay=%s",
                    overlay.id,
                    exc_info=True,
                )
        return LiveEventIngestionResult(
            event=created_event,
            actions_created=actions_created,
        )

    async def _touch_overlay(self, overlay: Overlay, now: datetime) -> None:
        await self.overlay_repository.update(
            overlay,
            ingest_token_last_used_at=now,
        )

    async def list_for_user(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
        overlay_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> list[LiveEvent]:
        return await self.repository.list_by_user(
            user_id,
            skip=skip,
            limit=limit,
            overlay_id=overlay_id,
            status=status,
            event_type=event_type,
        )

    async def count_for_user(
        self,
        user_id: UUID,
        overlay_id: UUID | None = None,
        status: LiveEventStatus | None = None,
        event_type: LiveEventType | None = None,
    ) -> int:
        return await self.repository.count_by_user(
            user_id,
            overlay_id=overlay_id,
            status=status,
            event_type=event_type,
        )

    async def get_for_user(self, user_id: UUID, event_id: UUID) -> LiveEvent:
        event = await self.repository.find_by_id_for_user(event_id, user_id)
        if event is None:
            raise NotFoundError("Live event not found")
        return event
