from typing import Annotated
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from adapters.api.dependencies.errors import domain_error_to_http
from adapters.api.dependencies.security import get_jwt_provider
from adapters.api.dependencies.services import (
    get_admin_service,
    get_user_service,
)
from domain.entities import Admin, User
from domain.exceptions import (
    AccountBlockedError,
    DomainError,
    ForbiddenError,
    InvalidTokenError,
    NotFoundError,
    UnauthorizedError,
)
from ports.services import AdminServiceInterface, UserServiceInterface
from ports.tokens import JwtProviderInterface

_bearer_scheme = HTTPBearer(auto_error=False)
BearerCredentials = Annotated[
    HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)
]


def _require_token(
    credentials: HTTPAuthorizationCredentials | None,
) -> str:
    if credentials is None or not credentials.credentials:
        raise UnauthorizedError("Authentication required")
    return credentials.credentials


async def get_current_admin(
    credentials: BearerCredentials,
    jwt_provider: Annotated[
        JwtProviderInterface, Depends(get_jwt_provider)
    ],
    service: Annotated[AdminServiceInterface, Depends(get_admin_service)],
) -> Admin:
    try:
        payload = jwt_provider.decode_access_token(
            _require_token(credentials)
        )
        raw_id = payload.get("admin_id")
        if raw_id is None:
            raise InvalidTokenError()
        try:
            admin_id = UUID(str(raw_id))
        except (TypeError, ValueError) as exc:
            raise InvalidTokenError() from exc
        try:
            return await service.get(admin_id)
        except NotFoundError as exc:
            raise InvalidTokenError() from exc
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


async def get_current_owner(
    current_admin: Annotated[Admin, Depends(get_current_admin)],
) -> Admin:
    if not current_admin.is_owner:
        raise domain_error_to_http(ForbiddenError("Owner access required"))
    return current_admin


async def get_current_user(
    credentials: BearerCredentials,
    jwt_provider: Annotated[
        JwtProviderInterface, Depends(get_jwt_provider)
    ],
    service: Annotated[UserServiceInterface, Depends(get_user_service)],
) -> User:
    try:
        payload = jwt_provider.decode_access_token(
            _require_token(credentials)
        )
        raw_id = payload.get("user_id")
        if raw_id is None:
            raise InvalidTokenError()
        try:
            user_id = UUID(str(raw_id))
        except (TypeError, ValueError) as exc:
            raise InvalidTokenError() from exc
        try:
            user = await service.get(user_id)
        except NotFoundError as exc:
            raise InvalidTokenError() from exc
        if user.is_blocked:
            raise AccountBlockedError()
        return user
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
