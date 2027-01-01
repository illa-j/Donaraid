from fastapi import HTTPException

from domain.exceptions import (
    ConflictError,
    DatabaseError,
    DomainError,
    ForbiddenError,
    NotFoundError,
    PaymentProviderError,
    ServiceUnavailableError,
    StorageError,
    UnauthorizedError,
    ValidationError,
)


def domain_error_to_http(exc: DomainError) -> HTTPException:
    if isinstance(exc, NotFoundError):
        return HTTPException(status_code=404, detail=exc.message)
    if isinstance(exc, ConflictError):
        return HTTPException(status_code=409, detail=exc.message)
    if isinstance(exc, ValidationError):
        return HTTPException(status_code=422, detail=str(exc))
    if isinstance(exc, UnauthorizedError):
        return HTTPException(status_code=401, detail=exc.message)
    if isinstance(exc, ForbiddenError):
        return HTTPException(status_code=403, detail=exc.message)
    if isinstance(exc, PaymentProviderError):
        return HTTPException(status_code=502, detail="Payment provider unavailable")
    if isinstance(exc, ServiceUnavailableError):
        return HTTPException(status_code=503, detail=exc.message)
    if isinstance(exc, StorageError):
        return HTTPException(status_code=502, detail="Object storage unavailable")
    if isinstance(exc, DatabaseError):
        return HTTPException(status_code=500, detail="Internal server error")
    return HTTPException(status_code=400, detail=exc.message)
