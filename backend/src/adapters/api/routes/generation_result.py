from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, UploadFile
from pydantic import ValidationError as PydanticValidationError

from adapters.api.dependencies import (
    domain_error_to_http,
    get_generation_pipeline_service,
)
from adapters.api.dependencies.generation import (
    get_generation_result_limits,
)
from adapters.api.files import read_upload_bounded
from adapters.api.schemas.api import (
    GenerationResultMetaSchema,
    GenerationResultUploadResponseSchema,
)
from adapters.api.security.result_upload import extract_result_token
from domain.entities import GenerationResultUpload
from domain.exceptions import DomainError
from domain.policies.generation_artifacts import ARTIFACT_FIELDS
from domain.services.generation_pipeline import GenerationPipelineService

router = APIRouter(prefix="/internal/generations", tags=["internal"])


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
    result_limits: Annotated[tuple[int, int], Depends(get_generation_result_limits)],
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
    token = extract_result_token(authorization, x_result_token)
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
    max_file_bytes, max_total_bytes = result_limits
    files: dict[str, bytes] = {}
    total = 0
    try:
        for name in ARTIFACT_FIELDS:
            upload = uploads[name]
            if upload is None:
                continue
            data, size = await read_upload_bounded(
                upload,
                already_read=total,
                max_file_bytes=max_file_bytes,
                max_total_bytes=max_total_bytes,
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
