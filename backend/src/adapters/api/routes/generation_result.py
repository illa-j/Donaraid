from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from pydantic import ValidationError as PydanticValidationError

from adapters.api.dependencies import (
    domain_error_to_http,
    get_generation_pipeline_service,
)
from adapters.schemas.api import (
    GenerationResultMetaSchema,
    GenerationResultUploadResponseSchema,
)
from adapters.settings import settings
from domain.entities import GenerationResultUpload
from domain.exceptions import DomainError, ValidationError
from domain.services.generation_pipeline import GenerationPipelineService

router = APIRouter(prefix="/internal/generations", tags=["internal"])

_ARTIFACT_FIELDS = (
    "static_glb",
    "preview_png",
    "rigged_glb",
    "rigged_fbx",
    "model_glb",
    "clip_glb",
    "metadata_json",
)


async def _read_bounded(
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


def _extract_token(authorization: str | None, x_result_token: str | None) -> str:
    if x_result_token and x_result_token.strip():
        return x_result_token.strip()
    if authorization:
        scheme, _, value = authorization.partition(" ")
        if scheme.lower() == "bearer" and value.strip():
            return value.strip()
    raise HTTPException(status_code=401, detail="Result upload token is required")


@router.post(
    "/{generation_id}/result",
    response_model=GenerationResultUploadResponseSchema,
    status_code=200,
)
async def upload_generation_result(
    generation_id: str,
    service: Annotated[
        GenerationPipelineService, Depends(get_generation_pipeline_service)
    ],
    result: Annotated[str, Form()],
    x_result_token: Annotated[str | None, Header(alias="X-Result-Token")] = None,
    authorization: Annotated[str | None, Header()] = None,
    static_glb: Annotated[UploadFile | None, File()] = None,
    preview_png: Annotated[UploadFile | None, File()] = None,
    rigged_glb: Annotated[UploadFile | None, File()] = None,
    rigged_fbx: Annotated[UploadFile | None, File()] = None,
    model_glb: Annotated[UploadFile | None, File()] = None,
    clip_glb: Annotated[UploadFile | None, File()] = None,
    metadata_json: Annotated[UploadFile | None, File()] = None,
) -> GenerationResultUploadResponseSchema:
    token = _extract_token(authorization, x_result_token)
    try:
        parsed_id = UUID(generation_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail="Generation not found") from exc
    if not service.verify_result_token(parsed_id, token):
        raise HTTPException(status_code=401, detail="Invalid result upload token")
    try:
        meta_schema = GenerationResultMetaSchema.model_validate_json(result)
    except PydanticValidationError as exc:
        raise HTTPException(
            status_code=422, detail="Invalid generation result metadata"
        ) from exc

    uploads = {
        "static_glb": static_glb,
        "preview_png": preview_png,
        "rigged_glb": rigged_glb,
        "rigged_fbx": rigged_fbx,
        "model_glb": model_glb,
        "clip_glb": clip_glb,
        "metadata_json": metadata_json,
    }
    generation_settings = settings.GENERATION_SETTINGS
    files: dict[str, bytes] = {}
    total = 0
    try:
        for name in _ARTIFACT_FIELDS:
            upload = uploads[name]
            if upload is None:
                continue
            data, size = await _read_bounded(
                upload,
                already_read=total,
                max_file_bytes=generation_settings.GENERATION_RESULT_MAX_FILE_BYTES,
                max_total_bytes=generation_settings.GENERATION_RESULT_MAX_TOTAL_BYTES,
            )
            if data:
                files[name] = data
                total += size
    except DomainError as exc:
        for upload in uploads.values():
            if upload is not None:
                await upload.close()
        raise domain_error_to_http(exc) from exc

    upload_payload = GenerationResultUpload(meta=meta_schema.model_dump(), files=files)
    try:
        completed = await service.complete_result_upload(
            parsed_id, token, upload_payload
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return GenerationResultUploadResponseSchema(
        status="processed", generation_id=completed.id
    )
