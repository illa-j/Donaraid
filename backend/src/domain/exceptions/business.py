from domain.exceptions import DomainError


class NotFoundError(DomainError):
    code = "not_found"

    def __init__(self, message: str = "Resource not found") -> None:
        super().__init__(message)


class ConflictError(DomainError):
    code = "conflict"

    def __init__(self, message: str = "Resource conflict") -> None:
        super().__init__(message)


class UnauthorizedError(DomainError):
    code = "unauthorized"

    def __init__(self, message: str = "Authentication required") -> None:
        super().__init__(message)


class ForbiddenError(DomainError):
    code = "forbidden"

    def __init__(self, message: str = "Permission denied") -> None:
        super().__init__(message)


class InsufficientBalanceError(DomainError):
    code = "insufficient_balance"

    def __init__(self, message: str = "Insufficient wallet balance") -> None:
        super().__init__(message)


class GenerationProviderError(DomainError):
    code = "generation_provider_error"

    def __init__(self, message: str = "Generation provider error") -> None:
        super().__init__(message)


class StorageError(DomainError):
    code = "storage_error"

    def __init__(self, message: str = "Object storage error") -> None:
        super().__init__(message)


class DuplicateIdempotencyKeyError(ConflictError):
    code = "duplicate_idempotency_key"

    def __init__(
        self, message: str = "Generation idempotency key already exists"
    ) -> None:
        super().__init__(message)


class ServiceUnavailableError(DomainError):
    code = "service_unavailable"

    def __init__(self, message: str = "Service temporarily unavailable") -> None:
        super().__init__(message)


class DuplicateLiveEventError(ConflictError):
    code = "duplicate_live_event"

    def __init__(self, message: str = "Live event already exists") -> None:
        super().__init__(message)
