from fastapi import UploadFile

from domain.exceptions import ValidationError


async def read_upload_bounded(
    upload: UploadFile,
    *,
    already_read: int = 0,
    max_file_bytes: int,
    max_total_bytes: int,
    field: str = "files",
    file_too_large_message: str = "Result artifact is too large",
    total_too_large_message: str = "Generation result is too large",
) -> tuple[bytes, int]:
    chunks: list[bytes] = []
    size = 0
    try:
        while True:
            chunk = await upload.read(1024 * 1024)
            if not chunk:
                break
            size += len(chunk)
            if size > max_file_bytes:
                raise ValidationError(field, file_too_large_message)
            if already_read + size > max_total_bytes:
                raise ValidationError(field, total_too_large_message)
            chunks.append(chunk)
    finally:
        await upload.close()
    return b"".join(chunks), size
