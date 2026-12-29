from decimal import Decimal

from domain.exceptions import NumberValidationError


class NumberValidator:
    @staticmethod
    def validate_number(
        key: str,
        value: int | float | Decimal,
        lt: int | float | Decimal | None = None,
        le: int | float | Decimal | None = None,
        gt: int | float | Decimal | None = None,
        ge: int | float | Decimal | None = None,
        ne: int | float | Decimal | None = None,
        message: str | None = None,
    ) -> int | float | Decimal:
        key = key.capitalize()
        if ne is not None and value == ne:
            raise NumberValidationError(key, message or f"must not be equal to {ne}")
        if lt is not None and not value < lt:
            raise NumberValidationError(key, message or f"must be less than {lt}")
        if le is not None and not value <= le:
            raise NumberValidationError(
                key, message or f"must be less than or equal to {le}"
            )
        if gt is not None and not value > gt:
            raise NumberValidationError(key, message or f"must be greater than {gt}")
        if ge is not None and not value >= ge:
            raise NumberValidationError(
                key, message or f"must be greater than or equal to {ge}"
            )
        return value
