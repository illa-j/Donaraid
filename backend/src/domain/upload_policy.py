from typing import Final

MAX_IMAGE_UPLOAD_BYTES: Final = 10 * 1024 * 1024

UPLOAD_CONTENT_TYPE_EXTENSIONS: Final[dict[str, str]] = {
    "image/png": "png",
    "image/jpeg": "jpg",
    "image/webp": "webp",
}

ALLOWED_UPLOAD_CONTENT_TYPES: Final = tuple(UPLOAD_CONTENT_TYPE_EXTENSIONS)
