from datetime import UTC, datetime, timedelta
from uuid import uuid7

import pytest

from domain.exceptions import ValidationError
from domain.services.upload import UploadService
from ports.services import PresignedUpload


class FakeStorage:
    def __init__(self) -> None:
        self.calls: list[dict[str, object]] = []
        self.error: Exception | None = None

    async def presign_upload(
        self, *, key: str, content_type: str, size_bytes: int
    ) -> PresignedUpload:
        self.calls.append(
            {"key": key, "content_type": content_type, "size_bytes": size_bytes}
        )
        if self.error is not None:
            raise self.error
        return PresignedUpload(
            upload_url=f"https://storage.example/{key}",
            method="PUT",
            headers={"Content-Type": content_type},
            key=key,
            public_url=f"https://cdn.example/{key}",
            expires_at=datetime.now(UTC) + timedelta(minutes=5),
        )

    async def presign_download(self, key: str) -> str:
        return key

    async def delete_prefix(self, prefix: str) -> int:
        return 0

    def public_url(self, key: str) -> str:
        return key


async def test_upload_service_builds_user_scoped_key_and_validates_input() -> None:
    storage = FakeStorage()
    service = UploadService(storage, max_bytes=1024)  # type: ignore[arg-type]
    user_id = uuid7()
    result = await service.presign_image_upload(
        user_id, content_type="image/png", size_bytes=100
    )
    assert result.key.startswith(f"users/{user_id}/uploads/")
    assert result.key.endswith(".png")
    assert storage.calls[0] == {
        "key": result.key,
        "content_type": "image/png",
        "size_bytes": 100,
    }

    await service.presign_image_upload(
        user_id, content_type="image/jpeg", size_bytes=1024
    )
    assert storage.calls[1]["key"].endswith(".jpg")  # type: ignore[union-attr]

    with pytest.raises(ValidationError, match="Unsupported image content type"):
        await service.presign_image_upload(
            user_id, content_type="image/gif", size_bytes=10
        )
    with pytest.raises(ValidationError, match="Image size must be between"):
        await service.presign_image_upload(
            user_id, content_type="image/png", size_bytes=0
        )
    with pytest.raises(ValidationError, match="Image size must be between"):
        await service.presign_image_upload(
            user_id, content_type="image/png", size_bytes=1025
        )

    storage.error = RuntimeError("storage down")
    with pytest.raises(RuntimeError, match="storage down"):
        await service.presign_image_upload(
            user_id, content_type="image/webp", size_bytes=10
        )
