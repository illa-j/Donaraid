# ruff: noqa: I001
from domain.exceptions.base import DomainError
from domain.exceptions.business import (
    ConflictError,
    DuplicateIdempotencyKeyError,
    DuplicateLiveEventError,
    GenerationProviderError,
    ForbiddenError,
    InsufficientBalanceError,
    NotFoundError,
    ServiceUnavailableError,
    StorageError,
    UnauthorizedError,
)
from domain.exceptions.auth import (
    AccountBlockedError,
    GoogleAuthError,
    InvalidCredentialsError,
    InvalidRefreshTokenError,
    InvalidTokenError,
    TelegramAuthError,
    TokenExpiredError,
)
from domain.exceptions.database import DatabaseError
from domain.exceptions.payments import (
    PaymentError,
    PaymentNotFoundError,
    PaymentNotPendingError,
    PaymentProviderError,
    PendingInvoiceExistsError,
)
from domain.exceptions.validation import (
    GenerationInputExpiredError,
    NumberValidationError,
    PasswordValidationError,
    TextValidationError,
    URLValidationError,
    UsernameValidationError,
    ValidationError,
)

__all__ = [
    "AccountBlockedError",
    "ConflictError",
    "DatabaseError",
    "DomainError",
    "DuplicateIdempotencyKeyError",
    "DuplicateLiveEventError",
    "ForbiddenError",
    "GenerationInputExpiredError",
    "GenerationProviderError",
    "GoogleAuthError",
    "InsufficientBalanceError",
    "InvalidCredentialsError",
    "InvalidRefreshTokenError",
    "InvalidTokenError",
    "NotFoundError",
    "NumberValidationError",
    "PasswordValidationError",
    "PaymentError",
    "PaymentNotFoundError",
    "PaymentNotPendingError",
    "PaymentProviderError",
    "PendingInvoiceExistsError",
    "ServiceUnavailableError",
    "StorageError",
    "TelegramAuthError",
    "TextValidationError",
    "TokenExpiredError",
    "URLValidationError",
    "UnauthorizedError",
    "UsernameValidationError",
    "ValidationError",
]
