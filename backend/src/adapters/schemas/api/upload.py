from typing import Literal

from pydantic import AwareDatetime, Field

from adapters.schemas.common.base import ApiSchema
from adapters.schemas.common.fields import UrlField
from domain.upload_policy import MAX_IMAGE_UPLOAD_BYTES

UploadContentType = Literal["image/png", "image/jpeg", "image/webp"]


class UploadPresignRequestSchema(ApiSchema):
    content_type: UploadContentType
    size_bytes: int = Field(gt=0, le=MAX_IMAGE_UPLOAD_BYTES)


class UploadPresignResponseSchema(ApiSchema):
    upload_url: UrlField
    method: Literal["PUT"]
    headers: dict[str, str]
    key: str = Field(min_length=1, max_length=512)
    public_url: UrlField
    expires_at: AwareDatetime


__all__ = [
    "UploadContentType",
    "UploadPresignRequestSchema",
    "UploadPresignResponseSchema",
]
