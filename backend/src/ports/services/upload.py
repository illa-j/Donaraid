from abc import ABC, abstractmethod
from uuid import UUID

from ports.services.object_storage import PresignedUpload


class UploadServiceInterface(ABC):
    @abstractmethod
    async def presign_image_upload(
        self, user_id: UUID, *, content_type: str, size_bytes: int
    ) -> PresignedUpload: ...
