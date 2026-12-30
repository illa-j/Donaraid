import asyncio
import logging
from typing import Any

import httpx
from pydantic import ValidationError

from adapters.schemas.providers.runpod import (
    RunPodStatusResponse,
    RunPodSubmitResponse,
)
from adapters.settings import GenerationSettings, settings
from domain.exceptions import GenerationProviderError
from ports.services import GenerationProviderInterface, ProviderJobStatus

logger = logging.getLogger(__name__)
_STATUS_MAP: dict[str, str] = {
    "IN_QUEUE": "in_queue",
    "IN_PROGRESS": "in_progress",
    "COMPLETED": "completed",
    "FAILED": "failed",
    "CANCELLED": "cancelled",
    "TIMED_OUT": "timed_out",
}


class RunPodGenerationProvider(GenerationProviderInterface):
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
            self._client = httpx.AsyncClient(timeout=self.config.RUNPOD_TIMEOUT_SECONDS)
        return self._client

    def _endpoint_url(self, suffix: str) -> str:
        endpoint_id = self.config.RUNPOD_ENDPOINT_ID
        if not endpoint_id or not self.config.RUNPOD_API_KEY:
            raise GenerationProviderError("RunPod is not configured")
        base = self.config.RUNPOD_API_BASE.rstrip("/")
        return f"{base}/{endpoint_id}/{suffix.lstrip('/')}"

    @property
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.config.RUNPOD_API_KEY}"}

    async def _request(
        self,
        method: str,
        url: str,
        *,
        json_body: dict[str, object] | None = None,
    ) -> httpx.Response:
        last_error: Exception | None = None
        for attempt in range(2):
            try:
                response = await self._http().request(
                    method,
                    url,
                    headers=self._headers,
                    json=json_body,
                )
            except httpx.TransportError as exc:
                last_error = exc
                if attempt == 0:
                    await asyncio.sleep(0.05)
                    continue
                raise GenerationProviderError("RunPod request failed") from exc
            if response.status_code >= 500 and attempt == 0:
                await asyncio.sleep(0.05)
                continue
            if response.status_code >= 400:
                raise GenerationProviderError(
                    f"RunPod request failed with status {response.status_code}"
                )
            return response
        raise GenerationProviderError("RunPod request failed") from last_error

    async def submit(self, task: str, payload: dict[str, object]) -> str:
        if not task.strip():
            raise GenerationProviderError("RunPod task is required")
        url = self._endpoint_url("run")
        response = await self._request(
            "POST",
            url,
            json_body={"input": {"task": task, **payload}},
        )
        try:
            parsed = RunPodSubmitResponse.model_validate_json(response.text)
        except ValidationError as exc:
            raise GenerationProviderError("RunPod returned invalid payload") from exc
        if not parsed.id.strip():
            raise GenerationProviderError("RunPod response has no job id")
        return parsed.id

    async def status(self, job_id: str) -> ProviderJobStatus:
        url = self._endpoint_url(f"status/{job_id}")
        response = await self._request("GET", url)
        try:
            parsed: Any = RunPodStatusResponse.model_validate_json(response.text)
        except ValidationError as exc:
            raise GenerationProviderError("RunPod returned invalid payload") from exc
        normalised_status: str = "unknown"
        if parsed.status:
            raw_status = str(parsed.status)
            normalised_status = _STATUS_MAP.get(raw_status) or raw_status.lower()
        progress = None
        if parsed.progress is not None and 0 <= parsed.progress <= 100:
            progress = int(parsed.progress)
        return ProviderJobStatus(
            job_id=job_id,
            status=normalised_status,
            output=parsed.output,
            error=parsed.error,
            progress=progress,
        )

    async def cancel(self, job_id: str) -> bool:
        url = self._endpoint_url(f"cancel/{job_id}")
        try:
            response = await self._http().post(url, headers=self._headers)
        except httpx.HTTPError:
            return False
        return response.status_code < 400

    async def aclose(self) -> None:
        if self._owns_client and self._client is not None:
            client = self._client
            self._client = None
            await client.aclose()
