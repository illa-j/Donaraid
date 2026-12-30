from typing import Annotated

from fastapi import APIRouter, Depends, status

from adapters.api.dependencies import domain_error_to_http, get_current_user
from adapters.api.dependencies.services import get_upload_service
from adapters.schemas.api.upload import (
    UploadPresignRequestSchema,
    UploadPresignResponseSchema,
)
from domain.entities import User
from domain.exceptions import DomainError
from ports.services import UploadServiceInterface

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post(
    "/presign",
    response_model=UploadPresignResponseSchema,
    status_code=status.HTTP_201_CREATED,
)
async def presign_upload(
    payload: UploadPresignRequestSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[UploadServiceInterface, Depends(get_upload_service)],
) -> UploadPresignResponseSchema:
    try:
        presigned = await service.presign_image_upload(
            current_user.id,
            content_type=payload.content_type,
            size_bytes=payload.size_bytes,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return UploadPresignResponseSchema.model_validate(presigned)
