from abc import ABC, abstractmethod
from uuid import UUID

from domain.entities import (
    ExtensionPairingCode,
    ExtensionPairingResult,
    LiveExtensionConnection,
)


class LiveExtensionServiceInterface(ABC):
    @abstractmethod
    async def create_pairing_code(
        self, user_id: UUID, overlay_id: UUID
    ) -> ExtensionPairingCode: ...

    @abstractmethod
    async def pair(
        self, code: str, device_name: str | None = None
    ) -> ExtensionPairingResult: ...

    @abstractmethod
    async def list_connections(
        self,
        user_id: UUID,
        skip: int = 0,
        limit: int = 100,
    ) -> list[LiveExtensionConnection]: ...

    @abstractmethod
    async def revoke_connection(self, user_id: UUID, connection_id: UUID) -> None: ...
