import logging
import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid7

from domain.constants.live_extension import (
    EXTENSION_PAIRING_CODE_ALPHABET,
    EXTENSION_PAIRING_CODE_LENGTH,
    EXTENSION_PAIRING_CODE_TTL_SECONDS,
)
from domain.entities import (
    ExtensionPairingCode,
    ExtensionPairingPayload,
    ExtensionPairingResult,
    LiveExtensionConnection,
)
from domain.exceptions import NotFoundError, UnauthorizedError
from domain.security import TokenManager
from ports.repositories import (
    LiveExtensionConnectionRepositoryInterface,
    OverlayRepositoryInterface,
    UnitOfWorkInterface,
)
from ports.services import (
    ExtensionPairingStoreInterface,
    LiveExtensionServiceInterface,
)

logger = logging.getLogger(__name__)


class LiveExtensionService(LiveExtensionServiceInterface):
    def __init__(
        self,
        connection_repository: LiveExtensionConnectionRepositoryInterface,
        overlay_repository: OverlayRepositoryInterface,
        pairing_store: ExtensionPairingStoreInterface,
        uow: UnitOfWorkInterface,
        *,
        pairing_code_ttl_seconds: int = EXTENSION_PAIRING_CODE_TTL_SECONDS,
    ) -> None:
        self.connection_repository = connection_repository
        self.overlay_repository = overlay_repository
        self.pairing_store = pairing_store
        self.uow = uow
        self.pairing_code_ttl_seconds = pairing_code_ttl_seconds

    @staticmethod
    def _normalize_code(code: str) -> str:
        return "".join(char for char in code.upper() if char.isalnum())

    @staticmethod
    def _format_code(raw_code: str) -> str:
        return f"{raw_code[:4]}-{raw_code[4:]}"

    def _generate_code(self) -> tuple[str, str]:
        raw_code = "".join(
            secrets.choice(EXTENSION_PAIRING_CODE_ALPHABET)
            for _ in range(EXTENSION_PAIRING_CODE_LENGTH)
        )
        return self._format_code(raw_code), raw_code

    async def create_pairing_code(
        self, user_id: UUID, overlay_id: UUID
    ) -> ExtensionPairingCode:
        overlay = await self.overlay_repository.find_by_id_for_user(overlay_id, user_id)
        if overlay is None:
            raise NotFoundError("Overlay not found")
        display_code, raw_code = self._generate_code()
        expires_at = datetime.now(UTC) + timedelta(
            seconds=self.pairing_code_ttl_seconds
        )
        await self.pairing_store.save(
            TokenManager.hash_token(raw_code),
            ExtensionPairingPayload(user_id=user_id, overlay_id=overlay_id),
            ttl_seconds=self.pairing_code_ttl_seconds,
        )
        return ExtensionPairingCode(code=display_code, expires_at=expires_at)

    async def pair(
        self, code: str, device_name: str | None = None
    ) -> ExtensionPairingResult:
        normalized_code = self._normalize_code(code)
        if not normalized_code:
            raise UnauthorizedError("Invalid or expired pairing code")
        payload = await self.pairing_store.consume(
            TokenManager.hash_token(normalized_code)
        )
        if payload is None:
            raise UnauthorizedError("Invalid or expired pairing code")
        overlay = await self.overlay_repository.find_by_id_for_user(
            payload.overlay_id, payload.user_id
        )
        if overlay is None:
            raise NotFoundError("Overlay not found")
        raw_token = TokenManager.generate_secure_token()
        connection = LiveExtensionConnection(
            id=uuid7(),
            user_id=payload.user_id,
            overlay_id=payload.overlay_id,
            token_hash=TokenManager.hash_token(raw_token),
            name=(device_name or "").strip() or None,
        )
        try:
            created = await self.connection_repository.create(connection)
            await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
        return ExtensionPairingResult(token=raw_token, connection=created)

    async def list_connections(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[LiveExtensionConnection]:
        return await self.connection_repository.list_active_by_user(
            user_id, skip=skip, limit=limit
        )

    async def revoke_connection(self, user_id: UUID, connection_id: UUID) -> None:
        connection = await self.connection_repository.find_by_id_for_user(
            connection_id, user_id
        )
        if connection is None:
            raise NotFoundError("Extension connection not found")
        try:
            if connection.revoked_at is None:
                await self.connection_repository.update(
                    connection, revoked_at=datetime.now(UTC)
                )
                await self.uow.commit()
        except Exception:
            await self.uow.rollback()
            raise
