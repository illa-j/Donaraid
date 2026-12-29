from datetime import datetime
from uuid import UUID

from pydantic import Field, model_validator

from adapters.api.schemas.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.fields import (
    BoolField,
    DescriptionField,
    Int32Field,
    NameField,
    NonNegativeInt,
)
from domain.enums import LiveEventType, LivePlatform


class LiveTriggerCreateSchema(ApiSchema):
    user_id: UUID
    character_id: UUID
    platform: LivePlatform
    event_type: LiveEventType
    event_key: NameField
    event_name: NameField
    animation_id: UUID | None = None
    line: DescriptionField | None = None
    cooldown_seconds: NonNegativeInt = 0
    priority: Int32Field = 0
    is_enabled: BoolField = True

    @model_validator(mode="after")
    def validate_action(self) -> "LiveTriggerCreateSchema":
        if self.animation_id is None and self.line is None:
            raise ValueError(
                "Either animation_id or line must be provided"
            )
        return self


class UserLiveTriggerCreateSchema(ApiSchema):
    character_id: UUID
    platform: LivePlatform
    event_type: LiveEventType
    event_key: NameField
    event_name: NameField
    animation_id: UUID | None = None
    line: DescriptionField | None = None
    cooldown_seconds: NonNegativeInt = 0
    priority: Int32Field = 0
    is_enabled: BoolField = True

    @model_validator(mode="after")
    def validate_action(self) -> "UserLiveTriggerCreateSchema":
        if self.animation_id is None and self.line is None:
            raise ValueError(
                "Either animation_id or line must be provided"
            )
        return self


class LiveTriggerUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset(
        {
            "platform",
            "event_type",
            "event_key",
            "event_name",
            "cooldown_seconds",
            "priority",
            "is_enabled",
        }
    )

    platform: LivePlatform | None = None
    event_type: LiveEventType | None = None
    event_key: NameField | None = None
    event_name: NameField | None = None
    animation_id: UUID | None = None
    line: DescriptionField | None = None
    cooldown_seconds: NonNegativeInt | None = None
    priority: Int32Field | None = None
    is_enabled: BoolField | None = None

    @model_validator(mode="after")
    def validate_action(self) -> "LiveTriggerUpdateSchema":
        if {"animation_id", "line"} <= self.model_fields_set:
            if self.animation_id is None and self.line is None:
                raise ValueError(
                    "Either animation_id or line must be provided"
                )
        return self


class LiveTriggerSchema(ApiSchema):
    id: UUID
    user_id: UUID
    character_id: UUID
    platform: LivePlatform
    event_type: LiveEventType
    event_key: str = Field(min_length=1, max_length=100)
    event_name: str = Field(min_length=1, max_length=100)
    animation_id: UUID | None = None
    line: str | None = Field(default=None, max_length=500)
    cooldown_seconds: int = Field(ge=0)
    priority: int
    is_enabled: bool
    created_at: datetime | None
    updated_at: datetime | None
