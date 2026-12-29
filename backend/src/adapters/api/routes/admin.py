from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from adapters.api.dependencies import (
    get_admin_service,
    get_current_admin,
    get_current_owner,
)
from adapters.api.routes.crud import domain_error_to_http
from adapters.api.schemas.admin import AdminCreateSchema, AdminSchema, AdminUpdateSchema
from adapters.api.schemas.auth import (
    AdminLoginSchema,
    ChangePasswordSchema,
    RefreshTokenSchema,
    TokenResponseSchema,
)
from domain.entities import Admin, TokenResponse as DomainTokenResponse
from domain.exceptions import DomainError, ForbiddenError
from ports.services import AdminServiceInterface

router = APIRouter(prefix="/admins", tags=["admins"])


def _token_response(tokens: DomainTokenResponse) -> TokenResponseSchema:
    return TokenResponseSchema(
        access_token=tokens.access_token,
        refresh_token=tokens.refresh_token,
    )


@router.post("/login", response_model=TokenResponseSchema)
async def login(
    payload: AdminLoginSchema,
    service: Annotated[AdminServiceInterface, Depends(get_admin_service)],
) -> TokenResponseSchema:
    try:
        tokens = await service.login(payload.username, payload.password)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return _token_response(tokens)


@router.post("/refresh", response_model=TokenResponseSchema)
async def refresh(
    payload: RefreshTokenSchema,
    service: Annotated[AdminServiceInterface, Depends(get_admin_service)],
) -> TokenResponseSchema:
    try:
        tokens = await service.refresh(payload.refresh_token)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return _token_response(tokens)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    payload: RefreshTokenSchema,
    service: Annotated[AdminServiceInterface, Depends(get_admin_service)],
) -> Response:
    try:
        await service.logout(payload.refresh_token)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/me", response_model=AdminSchema)
async def get_me(
    current_admin: Annotated[Admin, Depends(get_current_admin)],
) -> Admin:
    return current_admin


@router.post("/change-password", status_code=status.HTTP_204_NO_CONTENT)
async def change_password(
    payload: ChangePasswordSchema,
    current_admin: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[AdminServiceInterface, Depends(get_admin_service)],
) -> Response:
    try:
        if current_admin.id is None:
            raise ForbiddenError("Authenticated admin is required")
        await service.change_password(
            current_admin.id,
            payload.current_password,
            payload.new_password,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "",
    response_model=AdminSchema,
    status_code=status.HTTP_201_CREATED,
)
async def create_admin(
    payload: AdminCreateSchema,
    _: Annotated[Admin, Depends(get_current_owner)],
    service: Annotated[AdminServiceInterface, Depends(get_admin_service)],
) -> Admin:
    try:
        return await service.create_admin(
            payload.username, payload.password, payload.is_owner
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("", response_model=list[AdminSchema])
async def list_admins(
    _: Annotated[Admin, Depends(get_current_owner)],
    service: Annotated[AdminServiceInterface, Depends(get_admin_service)],
    skip: int = Query(default=0, ge=0),
    limit: int = Query(default=100, ge=1, le=500),
) -> list[Admin]:
    try:
        return await service.list(skip=skip, limit=limit)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/count", response_model=int)
async def count_admins(
    _: Annotated[Admin, Depends(get_current_owner)],
    service: Annotated[AdminServiceInterface, Depends(get_admin_service)],
) -> int:
    try:
        return await service.count()
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/{record_id}", response_model=AdminSchema)
async def get_admin(
    record_id: UUID,
    current_admin: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[AdminServiceInterface, Depends(get_admin_service)],
) -> Admin:
    try:
        if not current_admin.is_owner and current_admin.id != record_id:
            raise ForbiddenError("Permission denied")
        return await service.get(record_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.patch("/{record_id}", response_model=AdminSchema)
async def update_admin(
    record_id: UUID,
    payload: AdminUpdateSchema,
    current_admin: Annotated[Admin, Depends(get_current_admin)],
    service: Annotated[AdminServiceInterface, Depends(get_admin_service)],
) -> Admin:
    try:
        if not current_admin.is_owner:
            if current_admin.id != record_id:
                raise ForbiddenError("Permission denied")
            if payload.is_owner is not None:
                raise ForbiddenError("Only owners can change roles")
        return await service.update_admin(
            record_id,
            username=payload.username,
            raw_password=payload.password,
            is_owner=payload.is_owner,
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.delete(
    "/{record_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
async def delete_admin(
    record_id: UUID,
    current_admin: Annotated[Admin, Depends(get_current_owner)],
    service: Annotated[AdminServiceInterface, Depends(get_admin_service)],
) -> Response:
    try:
        if current_admin.id == record_id:
            raise ForbiddenError("Cannot delete your own account")
        await service.delete(record_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return Response(status_code=status.HTTP_204_NO_CONTENT)
