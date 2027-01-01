from domain.exceptions import DomainError


class ValidationError(DomainError, ValueError):
    code = "validation_error"

    def __init__(self, field: str, message: str):
        self.field = field
        self.message = message
        ValueError.__init__(self, f"{field}: {message}")


class TextValidationError(ValidationError):
    code = "text_validation_error"


class NumberValidationError(ValidationError):
    code = "number_validation_error"


class PasswordValidationError(ValidationError):
    code = "password_validation_error"

    def __init__(self, message: str):
        super().__init__(field="password", message=message)


class UsernameValidationError(ValidationError):
    code = "username_validation_error"

    def __init__(self, message: str):
        super().__init__(field="username", message=message)


class URLValidationError(ValidationError):
    code = "url_validation_error"

    def __init__(self, message: str):
        super().__init__(field="url", message=message)


class GenerationInputExpiredError(ValidationError):
    code = "generation_input_expired"

    def __init__(self) -> None:
        super().__init__("input_image", "Generation input is missing or expired")
