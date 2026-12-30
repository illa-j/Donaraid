from pydantic import BaseModel, ConfigDict


class RunPodSubmitResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    id: str


class RunPodStatusResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    status: str | None = None
    output: dict[str, object] | None = None
    error: str | None = None
    progress: float | None = None
