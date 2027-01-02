from abc import ABC, abstractmethod

from domain.entities import ExtensionPairingPayload


class ExtensionPairingStoreInterface(ABC):
    @abstractmethod
    async def save(
        self,
        code_hash: str,
        payload: ExtensionPairingPayload,
        *,
        ttl_seconds: int,
    ) -> None: ...

    @abstractmethod
    async def consume(self, code_hash: str) -> ExtensionPairingPayload | None: ...
