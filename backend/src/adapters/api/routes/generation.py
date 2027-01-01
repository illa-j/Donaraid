import base64
from typing import Annotated
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Form,
    Header,
    Query,
    UploadFile,
    status,
)

from adapters.api.dependencies import (
    domain_error_to_http,
    get_current_admin,
    get_current_user,
    get_generation_dispatch_queue,
    get_generation_image_max_bytes,
    get_generation_image_processor,
    get_generation_pipeline_service,
    get_generation_service,
)
from adapters.api.files import read_upload_bounded
from adapters.api.generation_scheduling import enqueue_pending_generation
from adapters.api.mappers import build_generation
from adapters.api.routes import create_crud_router
from adapters.schemas.api import (
    AnimationGenerationCreateSchema,
    GenerationCreateSchema,
    GenerationOptionsSchema,
    GenerationSchema,
    GenerationUpdateSchema,
)
from domain.entities import Generation, GenerationDraft, GenerationImageInput, User
from domain.enums import GenerationProvider, GenerationType
from domain.exceptions import DomainError, ValidationError
from domain.services.generation_pipeline import GenerationPipelineService
from ports.services import (
    GenerationDispatchQueueInterface,
    GenerationImageProcessorInterface,
    GenerationServiceInterface,
)

router = create_crud_router(
    prefix="/generations",
    tag="generations",
    service_dependency=get_generation_service,
    create_schema=GenerationCreateSchema,
    update_schema=GenerationUpdateSchema,
    read_schema=GenerationSchema,
    read_dependency=get_current_admin,
    create_dependency=get_current_admin,
    update_dependency=get_current_admin,
    delete_dependency=get_current_admin,
    build_entity=build_generation,
)

options_router = APIRouter(prefix="/generations", tags=["generations"])


@options_router.get("/options", response_model=GenerationOptionsSchema)
async def get_generation_options(
    service: Annotated[
        GenerationPipelineService, Depends(get_generation_pipeline_service)
    ],
) -> GenerationOptionsSchema:
    return GenerationOptionsSchema.model_validate(service.options())


user_router = APIRouter(prefix="/users/me/generations", tags=["generations"])


@user_router.get("", response_model=list[GenerationSchema])
async def list_my_generations(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[GenerationServiceInterface, Depends(get_generation_service)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[Generation]:
    try:
        return await service.list_for_user(current_user.id, skip=skip, limit=limit)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@user_router.get("/count", response_model=int)
async def count_my_generations(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[GenerationServiceInterface, Depends(get_generation_service)],
) -> int:
    try:
        return await service.count_for_user(current_user.id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@user_router.post(
    "/character",
    response_model=GenerationSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_my_character_generation(
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        GenerationPipelineService, Depends(get_generation_pipeline_service)
    ],
    image_processor: Annotated[
        GenerationImageProcessorInterface, Depends(get_generation_image_processor)
    ],
    queue: Annotated[
        GenerationDispatchQueueInterface, Depends(get_generation_dispatch_queue)
    ],
    image: Annotated[UploadFile, File()],
    prompt: Annotated[str, Form(min_length=1, max_length=1024)],
    provider: Annotated[str, Form()],
    max_image_bytes: Annotated[int, Depends(get_generation_image_max_bytes)],
    idempotency_key: Annotated[
        str | None, Header(alias="Idempotency-Key", max_length=128)
    ] = None,
) -> Generation:
    try:
        if provider != GenerationProvider.HUNYUAN.value:
            raise ValidationError("provider", "Choose a supported character provider")
        data, _ = await read_upload_bounded(
            image,
            max_file_bytes=max_image_bytes,
            max_total_bytes=max_image_bytes,
            field="image",
            file_too_large_message=(
                f"Image must be {max_image_bytes // (1024 * 1024)} MB or smaller."
            ),
        )
        normalized = await image_processor.normalize(
            data, content_type=image.content_type
        )
        draft = GenerationDraft(
            type=GenerationType.CHARACTER,
            provider=provider,
            prompt=prompt,
            input_image=GenerationImageInput(
                image_base64=base64.b64encode(normalized.data).decode("ascii"),
                image_mime=normalized.content_type,
                image_sha256=normalized.sha256,
                size_bytes=len(normalized.data),
            ),
        )
        generation = await service.create_character_for_user(
            current_user.id, draft, idempotency_key=idempotency_key
        )
        await enqueue_pending_generation(queue, generation)
        return generation
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@user_router.get("/{generation_id}", response_model=GenerationSchema)
async def get_my_generation(
    generation_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[GenerationServiceInterface, Depends(get_generation_service)],
) -> Generation:
    try:
        return await service.get_for_user(current_user.id, generation_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@user_router.post(
    "", response_model=GenerationSchema, status_code=status.HTTP_201_CREATED
)
async def create_my_generation(
    payload: AnimationGenerationCreateSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        GenerationPipelineService, Depends(get_generation_pipeline_service)
    ],
    queue: Annotated[
        GenerationDispatchQueueInterface, Depends(get_generation_dispatch_queue)
    ],
) -> Generation:
    try:
        if payload.type is not GenerationType.ANIMATION:
            raise ValidationError("type", "Use the character upload endpoint")
        generation = await service.create_for_user(current_user.id, payload.to_draft())
        await enqueue_pending_generation(queue, generation)
        return generation
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@user_router.post(
    "/{generation_id}/retry",
    response_model=GenerationSchema,
    status_code=status.HTTP_201_CREATED,
)
async def retry_my_generation(
    generation_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        GenerationPipelineService, Depends(get_generation_pipeline_service)
    ],
    queue: Annotated[
        GenerationDispatchQueueInterface, Depends(get_generation_dispatch_queue)
    ],
) -> Generation:
    try:
        generation = await service.retry_for_user(current_user.id, generation_id)
        await enqueue_pending_generation(queue, generation)
        return generation
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
