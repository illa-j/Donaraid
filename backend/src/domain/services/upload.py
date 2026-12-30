from uuid import UUID, uuid7

from domain.exceptions import ValidationError
from domain.upload_policy import (
    ALLOWED_UPLOAD_CONTENT_TYPES,
    MAX_IMAGE_UPLOAD_BYTES,
    UPLOAD_CONTENT_TYPE_EXTENSIONS,
)
from ports.services import (
    ObjectStorageInterface,
    PresignedUpload,
    UploadServiceInterface,
)


class UploadService(UploadServiceInterface):
    def __init__(
        self,
        storage: ObjectStorageInterface,
        *,
        max_bytes: int = MAX_IMAGE_UPLOAD_BYTES,
    ) -> None:
        self.storage = storage
        self.max_bytes = max_bytes

    async def presign_image_upload(
        self, user_id: UUID, *, content_type: str, size_bytes: int
    ) -> PresignedUpload:
        if content_type not in ALLOWED_UPLOAD_CONTENT_TYPES:
            raise ValidationError("content_type", "Unsupported image content type")
        if size_bytes <= 0 or size_bytes > self.max_bytes:
            raise ValidationError(
                "size_bytes", f"Image size must be between 1 and {self.max_bytes} bytes"
            )
        extension = UPLOAD_CONTENT_TYPE_EXTENSIONS[content_type]
        key = f"users/{user_id}/uploads/{uuid7()}.{extension}"
        return await self.storage.presign_upload(
            key=key,
            content_type=content_type,
            size_bytes=size_bytes,
        )
