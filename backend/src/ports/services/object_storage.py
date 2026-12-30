from abc import ABC, abstractmethod
from dataclasses import dataclass
from datetime import datetime


@dataclass
class PresignedUpload:
    upload_url: str
    method: str
    headers: dict[str, str]
    key: str
    public_url: str
    expires_at: datetime


class ObjectStorageInterface(ABC):
    @abstractmethod
    async def presign_upload(
        self, *, key: str, content_type: str, size_bytes: int
    ) -> PresignedUpload: ...

    @abstractmethod
    async def presign_download(self, key: str) -> str: ...

    @abstractmethod
    async def delete_prefix(self, prefix: str) -> int: ...

    @abstractmethod
    def public_url(self, key: str) -> str: ...
