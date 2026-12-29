from domain.exceptions.business import ForbiddenError, UnauthorizedError


class InvalidCredentialsError(UnauthorizedError):
    code = "invalid_credentials"

    def __init__(self, message: str = "Invalid username or password") -> None:
        super().__init__(message)


class InvalidTokenError(UnauthorizedError):
    code = "invalid_token"

    def __init__(self, message: str = "Invalid token") -> None:
        super().__init__(message)


class TokenExpiredError(UnauthorizedError):
    code = "token_expired"

    def __init__(self, message: str = "Token has expired") -> None:
        super().__init__(message)


class InvalidRefreshTokenError(UnauthorizedError):
    code = "invalid_refresh_token"

    def __init__(self, message: str = "Invalid refresh token") -> None:
        super().__init__(message)


class AccountBlockedError(ForbiddenError):
    code = "account_blocked"

    def __init__(self, message: str = "Account is blocked") -> None:
        super().__init__(message)


class TelegramAuthError(UnauthorizedError):
    code = "telegram_auth_error"

    def __init__(self, message: str = "Telegram authentication failed") -> None:
        super().__init__(message)


class GoogleAuthError(UnauthorizedError):
    code = "google_auth_error"

    def __init__(self, message: str = "Google authentication failed") -> None:
        super().__init__(message)
