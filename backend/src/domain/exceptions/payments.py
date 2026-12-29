from domain.exceptions.base import DomainError
from domain.exceptions.business import ConflictError, NotFoundError


class PaymentError(DomainError):
    code = "payment_error"

    def __init__(self, message: str = "Payment operation failed") -> None:
        super().__init__(message)


class PaymentNotFoundError(NotFoundError):
    code = "payment_not_found"

    def __init__(self, message: str = "Payment not found") -> None:
        super().__init__(message)


class PaymentNotPendingError(ConflictError):
    code = "payment_not_pending"

    def __init__(self, message: str = "Payment is not pending") -> None:
        super().__init__(message)


class PendingInvoiceExistsError(ConflictError):
    code = "pending_invoice_exists"

    def __init__(self, message: str = "A pending invoice already exists") -> None:
        super().__init__(message)


class PaymentProviderError(DomainError):
    code = "payment_provider_error"

    def __init__(self, message: str = "Payment provider error") -> None:
        super().__init__(message)
