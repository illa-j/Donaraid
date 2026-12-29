import pytest
from fastapi import HTTPException

from adapters.api.dependencies.errors import domain_error_to_http
from domain.exceptions import (
    ConflictError,
    DatabaseError,
    DomainError,
    ForbiddenError,
    NotFoundError,
    PaymentProviderError,
    UnauthorizedError,
    ValidationError,
)


@pytest.mark.parametrize(
    ("error", "status_code", "detail"),
    [
        (NotFoundError("missing"), 404, "missing"),
        (ConflictError("duplicate"), 409, "duplicate"),
        (ValidationError("field", "bad"), 422, "field: bad"),
        (UnauthorizedError("auth"), 401, "auth"),
        (ForbiddenError("denied"), 403, "denied"),
        (PaymentProviderError(), 502, "Payment provider unavailable"),
        (DatabaseError(), 500, "Internal server error"),
        (DomainError("custom"), 400, "custom"),
    ],
)
def test_domain_error_to_http_mapping(
    error: DomainError, status_code: int, detail: str
) -> None:
    http_error = domain_error_to_http(error)
    assert isinstance(http_error, HTTPException)
    assert http_error.status_code == status_code
    assert http_error.detail == detail
