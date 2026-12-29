class DomainError(Exception):
    """Base class for expected domain-level errors.

    Domain errors are independent of the transport layer: they carry a stable
    machine-readable ``code`` and a human-readable ``message``, while HTTP
    status mapping is owned by the API adapter.
    """

    code: str = "domain_error"

    def __init__(self, message: str = "Domain error") -> None:
        self.message = message
        super().__init__(message)
