from pydantic import AnyHttpUrl, BaseModel, ConfigDict, Field


class TencentHy3DRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")
    model: str = "hy3d-3.6"
    prompt: str
    image_url: str
    seed: int


class TencentHy3DResponse(BaseModel):
    model_config = ConfigDict(extra="ignore")
    static_glb_url: AnyHttpUrl
    preview_url: AnyHttpUrl | None = None
    metadata: dict[str, object] = Field(default_factory=dict)
