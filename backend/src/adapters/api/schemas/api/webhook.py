from pydantic import Field, model_validator

from adapters.api.schemas.common.base import ApiSchema


class RunPodWebhookSchema(ApiSchema):
    id: str | None = Field(default=None, min_length=1, max_length=255)
    job_id: str | None = Field(default=None, min_length=1, max_length=255)

    @model_validator(mode="after")
    def validate_job_identifier(self) -> RunPodWebhookSchema:
        if not (self.id or self.job_id):
            raise ValueError("Webhook payload must contain id or job_id")
        return self

    @property
    def runpod_job_id(self) -> str:
        return str(self.id or self.job_id)
