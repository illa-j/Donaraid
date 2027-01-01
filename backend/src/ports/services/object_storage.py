from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass(frozen=True)
class StoredObject:
    key: str
    public_url: str


class ObjectStorageInterface(ABC):
    """Backend-only object storage.

    MinIO/S3 credentials stay on the backend; RunPod workers only receive
    short-lived signed callbacks and never talk to object storage directly.
    """

    @abstractmethod
    async def put_bytes(
        self, key: str, data: bytes, *, content_type: str
    ) -> StoredObject: ...

    @abstractmethod
    async def get_bytes(self, key: str) -> bytes: ...

    @abstractmethod
    async def delete_prefix(self, prefix: str) -> int: ...

    @abstractmethod
    def public_url(self, key: str) -> str: ...

    @abstractmethod
    def key_from_url(self, url: str) -> str | None: ...
