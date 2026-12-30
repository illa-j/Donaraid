import httpx
from pydantic import ValidationError

from adapters.schemas.providers.tencent3d import (
    TencentHy3DRequest,
    TencentHy3DResponse,
)
from adapters.settings import GenerationSettings, settings
from domain.exceptions import GenerationProviderError
from ports.services import CharacterModelProviderInterface, CharacterSourceAssets


class TencentHy3D36Client(CharacterModelProviderInterface):
    def __init__(
        self,
        config: GenerationSettings | None = None,
        *,
        client: httpx.AsyncClient | None = None,
    ) -> None:
        self.config = config or settings.GENERATION_SETTINGS
        self._client = client
        self._owns_client = client is None

    def _http(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(timeout=self.config.HY3D_TIMEOUT_SECONDS)
        return self._client

    async def generate(
        self, *, prompt: str, image_url: str, seed: int
    ) -> CharacterSourceAssets:
        if not self.config.HY3D_API_URL or not self.config.HY3D_API_KEY:
            raise GenerationProviderError("Hy3D 3.6 API is not configured")
        request = TencentHy3DRequest(prompt=prompt, image_url=image_url, seed=seed)
        try:
            response = await self._http().post(
                self.config.HY3D_API_URL,
                headers={"Authorization": f"Bearer {self.config.HY3D_API_KEY}"},
                json=request.model_dump(),
            )
        except httpx.HTTPError as exc:
            raise GenerationProviderError("Hy3D 3.6 request failed") from exc
        if response.status_code >= 400:
            raise GenerationProviderError(
                f"Hy3D 3.6 failed with status {response.status_code}"
            )
        try:
            parsed = TencentHy3DResponse.model_validate_json(response.text)
        except ValidationError as exc:
            raise GenerationProviderError("Hy3D 3.6 returned invalid payload") from exc
        return CharacterSourceAssets(
            static_glb_url=str(parsed.static_glb_url),
            preview_url=str(parsed.preview_url) if parsed.preview_url else None,
            metadata=parsed.metadata,
        )

    async def aclose(self) -> None:
        if self._owns_client and self._client is not None:
            client = self._client
            self._client = None
            await client.aclose()
