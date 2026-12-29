from datetime import datetime
from uuid import UUID

from pydantic import AwareDatetime, Field, model_validator

from adapters.api.schemas.base import ApiSchema, PartialUpdateSchema
from adapters.api.schemas.fields import Text255Field
from domain.enums import LivePlatform, StreamStatus


def _validate_session_dates(
    started_at: datetime | None, ended_at: datetime | None
) -> None:
    if started_at is not None and ended_at is not None:
        if ended_at < started_at:
            raise ValueError("ended_at cannot be earlier than started_at")


class StreamSessionCreateSchema(ApiSchema):
    user_id: UUID
    channel_id: UUID
    overlay_id: UUID
    character_id: UUID
    platform: LivePlatform
    status: StreamStatus = StreamStatus.SCHEDULED
    external_stream_id: Text255Field | None = None
    title: Text255Field | None = None
    started_at: AwareDatetime | None = None
    ended_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> "StreamSessionCreateSchema":
        _validate_session_dates(self.started_at, self.ended_at)
        return self


class UserStreamSessionCreateSchema(ApiSchema):
    channel_id: UUID
    overlay_id: UUID
    character_id: UUID
    platform: LivePlatform
    status: StreamStatus = StreamStatus.SCHEDULED
    external_stream_id: Text255Field | None = None
    title: Text255Field | None = None
    started_at: AwareDatetime | None = None
    ended_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> "UserStreamSessionCreateSchema":
        _validate_session_dates(self.started_at, self.ended_at)
        return self


class StreamSessionUpdateSchema(PartialUpdateSchema):
    NON_NULLABLE_FIELDS = frozenset({"platform", "status"})

    platform: LivePlatform | None = None
    status: StreamStatus | None = None
    external_stream_id: Text255Field | None = None
    title: Text255Field | None = None
    started_at: AwareDatetime | None = None
    ended_at: AwareDatetime | None = None

    @model_validator(mode="after")
    def validate_dates(self) -> "StreamSessionUpdateSchema":
        if {"started_at", "ended_at"} <= self.model_fields_set:
            _validate_session_dates(self.started_at, self.ended_at)
        return self


class StreamSessionSchema(ApiSchema):
    id: UUID
    user_id: UUID
    channel_id: UUID
    overlay_id: UUID
    character_id: UUID
    platform: LivePlatform
    status: StreamStatus
    external_stream_id: str | None = Field(default=None, max_length=255)
    title: str | None = Field(default=None, max_length=255)
    started_at: datetime | None = None
    ended_at: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None
