from typing import Any, ClassVar

from pydantic import (
    BaseModel,
    ConfigDict,
    model_validator,
)


class ApiSchema(BaseModel):
    model_config = ConfigDict(
        from_attributes=True,
        extra="forbid",
        str_strip_whitespace=True,
    )


class PartialUpdateSchema(ApiSchema):
    NON_NULLABLE_FIELDS: ClassVar[frozenset[str]] = frozenset()

    @model_validator(mode="before")
    @classmethod
    def validate_patch_payload(cls, data: Any) -> Any:
        if not isinstance(data, dict):
            return data
        if not data:
            raise ValueError("At least one field must be provided")
        for field_name in cls.NON_NULLABLE_FIELDS:
            if field_name in data and data[field_name] is None:
                raise ValueError(f"{field_name} cannot be null")
        return data
