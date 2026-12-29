from domain.exceptions.base import DomainError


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
