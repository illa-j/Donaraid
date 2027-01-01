from collections.abc import Callable
from typing import Annotated, cast
from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from fastapi.params import Depends as DependsParam
from pydantic import BaseModel

from adapters.api.dependencies import domain_error_to_http, get_current_user
from domain.entities import User
from domain.exceptions import DomainError
from ports.services import (
    CrudServiceInterface,
    ReadOnlyCrudServiceInterface,
    UserOwnedServiceInterface,
)


def _route_dependencies(
    dependency: Callable[..., object] | None,
) -> list[DependsParam]:
    return [Depends(dependency)] if dependency is not None else []


def create_crud_router[
    EntityT,
    CreateSchemaT: BaseModel,
    UpdateSchemaT: BaseModel,
    ReadSchemaT: BaseModel,
](
    *,
    prefix: str,
    tag: str,
    service_dependency: Callable[..., object],
    create_schema: type[CreateSchemaT],
    update_schema: type[UpdateSchemaT],
    read_schema: type[ReadSchemaT],
    build_entity: Callable[[CreateSchemaT], EntityT],
    read_dependency: Callable[..., object] | None = None,
    create_dependency: Callable[..., object] | None = None,
    update_dependency: Callable[..., object] | None = None,
    delete_dependency: Callable[..., object] | None = None,
) -> APIRouter:
    router = APIRouter(prefix=prefix, tags=[tag])

    @router.post(
        "",
        response_model=read_schema,
        status_code=status.HTTP_201_CREATED,
        dependencies=_route_dependencies(create_dependency),
    )
    async def create(
        payload: create_schema,  # pyright: ignore[reportInvalidTypeForm]
        service: Annotated[CrudServiceInterface[EntityT], Depends(service_dependency)],
    ) -> EntityT:
        try:
            return await service.create(build_entity(cast("CreateSchemaT", payload)))
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc

    @router.get(
        "",
        response_model=list[read_schema],
        dependencies=_route_dependencies(read_dependency),
    )
    async def list_items(
        service: Annotated[CrudServiceInterface[EntityT], Depends(service_dependency)],
        skip: Annotated[int, Query(ge=0)] = 0,
        limit: Annotated[int, Query(ge=1, le=500)] = 100,
    ) -> list[EntityT]:
        try:
            return await service.list(skip=skip, limit=limit)
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc

    @router.get(
        "/count",
        response_model=int,
        dependencies=_route_dependencies(read_dependency),
    )
    async def count_items(
        service: Annotated[CrudServiceInterface[EntityT], Depends(service_dependency)],
    ) -> int:
        try:
            return await service.count()
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc

    @router.get(
        "/{record_id}",
        response_model=read_schema,
        dependencies=_route_dependencies(read_dependency),
    )
    async def get_item(
        record_id: UUID,
        service: Annotated[CrudServiceInterface[EntityT], Depends(service_dependency)],
    ) -> EntityT:
        try:
            return await service.get(record_id)
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc

    @router.patch(
        "/{record_id}",
        response_model=read_schema,
        dependencies=_route_dependencies(update_dependency),
    )
    async def update_item(
        record_id: UUID,
        payload: update_schema,  # pyright: ignore[reportInvalidTypeForm]
        service: Annotated[CrudServiceInterface[EntityT], Depends(service_dependency)],
    ) -> EntityT:
        try:
            validated = cast("UpdateSchemaT", payload)
            fields = validated.model_dump(exclude_unset=True)
            return await service.update(record_id, **fields)
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc

    @router.delete(
        "/{record_id}",
        status_code=status.HTTP_204_NO_CONTENT,
        dependencies=_route_dependencies(delete_dependency),
    )
    async def delete_item(
        record_id: UUID,
        service: Annotated[CrudServiceInterface[EntityT], Depends(service_dependency)],
    ) -> Response:
        try:
            await service.delete(record_id)
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return router


def create_read_only_crud_router[EntityT, ReadSchemaT: BaseModel](
    *,
    prefix: str,
    tag: str,
    service_dependency: Callable[..., object],
    read_schema: type[ReadSchemaT],
    read_dependency: Callable[..., object] | None = None,
) -> APIRouter:
    router = APIRouter(prefix=prefix, tags=[tag])

    @router.get(
        "",
        response_model=list[read_schema],
        dependencies=_route_dependencies(read_dependency),
    )
    async def list_items(
        service: Annotated[
            ReadOnlyCrudServiceInterface[EntityT], Depends(service_dependency)
        ],
        skip: Annotated[int, Query(ge=0)] = 0,
        limit: Annotated[int, Query(ge=1, le=500)] = 100,
    ) -> list[EntityT]:
        try:
            return await service.list(skip=skip, limit=limit)
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc

    @router.get(
        "/count",
        response_model=int,
        dependencies=_route_dependencies(read_dependency),
    )
    async def count_items(
        service: Annotated[
            ReadOnlyCrudServiceInterface[EntityT], Depends(service_dependency)
        ],
    ) -> int:
        try:
            return await service.count()
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc

    @router.get(
        "/{record_id}",
        response_model=read_schema,
        dependencies=_route_dependencies(read_dependency),
    )
    async def get_item(
        record_id: UUID,
        service: Annotated[
            ReadOnlyCrudServiceInterface[EntityT], Depends(service_dependency)
        ],
    ) -> EntityT:
        try:
            return await service.get(record_id)
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc

    return router


def create_user_crud_router[
    EntityT,
    CreateSchemaT: BaseModel,
    UpdateSchemaT: BaseModel,
    ReadSchemaT: BaseModel,
](
    *,
    prefix: str,
    tag: str,
    service_dependency: Callable[..., object],
    create_schema: type[CreateSchemaT],
    update_schema: type[UpdateSchemaT],
    read_schema: type[ReadSchemaT],
    build_entity: Callable[[CreateSchemaT, UUID], EntityT],
) -> APIRouter:
    router = APIRouter(prefix=prefix, tags=[tag])

    @router.post(
        "",
        response_model=read_schema,
        status_code=status.HTTP_201_CREATED,
    )
    async def create(
        payload: create_schema,  # pyright: ignore[reportInvalidTypeForm]
        current_user: Annotated[User, Depends(get_current_user)],
        service: Annotated[
            UserOwnedServiceInterface[EntityT], Depends(service_dependency)
        ],
    ) -> EntityT:
        try:
            return await service.create_for_user(
                current_user.id,
                build_entity(cast("CreateSchemaT", payload), current_user.id),
            )
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc

    @router.get("", response_model=list[read_schema])
    async def list_items(
        current_user: Annotated[User, Depends(get_current_user)],
        service: Annotated[
            UserOwnedServiceInterface[EntityT], Depends(service_dependency)
        ],
        skip: Annotated[int, Query(ge=0)] = 0,
        limit: Annotated[int, Query(ge=1, le=500)] = 100,
    ) -> list[EntityT]:
        try:
            return await service.list_for_user(current_user.id, skip=skip, limit=limit)
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc

    @router.get("/count", response_model=int)
    async def count_items(
        current_user: Annotated[User, Depends(get_current_user)],
        service: Annotated[
            UserOwnedServiceInterface[EntityT], Depends(service_dependency)
        ],
    ) -> int:
        try:
            return await service.count_for_user(current_user.id)
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc

    @router.get("/{record_id}", response_model=read_schema)
    async def get_item(
        record_id: UUID,
        current_user: Annotated[User, Depends(get_current_user)],
        service: Annotated[
            UserOwnedServiceInterface[EntityT], Depends(service_dependency)
        ],
    ) -> EntityT:
        try:
            return await service.get_for_user(current_user.id, record_id)
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc

    @router.patch("/{record_id}", response_model=read_schema)
    async def update_item(
        record_id: UUID,
        payload: update_schema,  # pyright: ignore[reportInvalidTypeForm]
        current_user: Annotated[User, Depends(get_current_user)],
        service: Annotated[
            UserOwnedServiceInterface[EntityT], Depends(service_dependency)
        ],
    ) -> EntityT:
        try:
            validated = cast("UpdateSchemaT", payload)
            fields = validated.model_dump(exclude_unset=True)
            return await service.update_for_user(current_user.id, record_id, **fields)
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc

    @router.delete(
        "/{record_id}",
        status_code=status.HTTP_204_NO_CONTENT,
    )
    async def delete_item(
        record_id: UUID,
        current_user: Annotated[User, Depends(get_current_user)],
        service: Annotated[
            UserOwnedServiceInterface[EntityT], Depends(service_dependency)
        ],
    ) -> Response:
        try:
            await service.delete_for_user(current_user.id, record_id)
        except DomainError as exc:
            raise domain_error_to_http(exc) from exc
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return router
