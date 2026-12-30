from typing import Annotated
from uuid import UUID, uuid7

from fastapi import APIRouter, Depends, Query, status

from adapters.api.dependencies import (
    domain_error_to_http,
    get_current_admin,
    get_current_user,
    get_generation_pipeline_service,
    get_generation_service,
)
from adapters.api.routes import create_crud_router
from adapters.schemas.api import (
    GenerationCreateSchema,
    GenerationOptionsSchema,
    GenerationSchema,
    GenerationUpdateSchema,
)
from adapters.schemas.api.generation import UserGenerationCreateSchema
from domain.entities import Generation, User
from domain.exceptions import DomainError
from domain.services.generation_pipeline import GenerationPipelineService
from ports.services import GenerationServiceInterface


def _build_generation(payload: GenerationCreateSchema) -> Generation:
    return Generation(id=uuid7(), **payload.model_dump())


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
    build_entity=_build_generation,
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
    payload: UserGenerationCreateSchema,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        GenerationPipelineService, Depends(get_generation_pipeline_service)
    ],
) -> Generation:
    try:
        return await service.create_for_user(current_user.id, payload.to_draft())
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@user_router.post("/{generation_id}/cancel", response_model=GenerationSchema)
async def cancel_my_generation(
    generation_id: UUID,
    current_user: Annotated[User, Depends(get_current_user)],
    service: Annotated[
        GenerationPipelineService, Depends(get_generation_pipeline_service)
    ],
) -> Generation:
    try:
        return await service.cancel_for_user(current_user.id, generation_id)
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
) -> Generation:
    try:
        return await service.retry_for_user(current_user.id, generation_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
