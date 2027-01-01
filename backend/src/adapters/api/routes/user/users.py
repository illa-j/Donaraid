from typing import Annotated
from uuid import UUID, uuid7

from fastapi import (
    APIRouter,
    Depends,
    Query,
    Response,
    status,
)

from adapters.api.dependencies import (
    get_current_admin,
    get_user_service,
)
from adapters.api.routes import domain_error_to_http
from adapters.api.schemas.api import (
    UserCreateSchema,
    UserSchema,
    UserUpdateSchema,
)
from domain.entities import Admin, User
from domain.exceptions import DomainError
from ports.services import (
    UserServiceInterface,
)

router = APIRouter(tags=["users"])


@router.post(
    "",
    response_model=UserSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_user(
    payload: UserCreateSchema,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.create(User(id=uuid7(), **payload.model_dump()))
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("", response_model=list[UserSchema])
async def list_users(
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[User]:
    try:
        return await service.list(skip=skip, limit=limit)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/count", response_model=int)
async def count_users(
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> int:
    try:
        return await service.count()
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/{record_id}", response_model=UserSchema)
async def get_user(
    record_id: UUID,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.get(record_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.patch("/{record_id}", response_model=UserSchema)
async def update_user(
    record_id: UUID,
    payload: UserUpdateSchema,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.update(record_id, **payload.model_dump(exclude_unset=True))
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.delete(
    "/{record_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_user(
    record_id: UUID,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> Response:
    try:
        await service.delete(record_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post("/{record_id}/block", response_model=UserSchema)
async def block_user(
    record_id: UUID,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.set_blocked(record_id, True)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.post("/{record_id}/unblock", response_model=UserSchema)
async def unblock_user(
    record_id: UUID,
    _: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        return await service.set_blocked(record_id, False)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
