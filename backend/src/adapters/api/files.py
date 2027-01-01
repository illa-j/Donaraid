from fastapi import UploadFile

from domain.exceptions import ValidationError


async def read_upload_bounded(
    upload: UploadFile,
    *,
    already_read: int,
    max_file_bytes: int,
    max_total_bytes: int,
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
                raise ValidationError("files", "Result artifact is too large")
            if already_read + size > max_total_bytes:
                raise ValidationError("files", "Generation result is too large")
            chunks.append(chunk)
    finally:
        await upload.close()
    return b"".join(chunks), size
