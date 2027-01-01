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
from domain.entities import ProviderJobStatus
from domain.exceptions import GenerationProviderError
from ports.services import GenerationProviderInterface

logger = logging.getLogger(__name__)
_STATUS_MAP: dict[str, str] = {
    "IN_QUEUE": "in_queue",
    "IN_PROGRESS": "in_progress",
    "COMPLETED": "completed",
    "FAILED": "failed",
    "CANCELLED": "cancelled",
    "TIMED_OUT": "timed_out",
}
_SUBMIT_ATTEMPTS = 3
_SUBMIT_RETRY_DELAY_SECONDS = 0.1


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
        request_timeout: float | None = None,
        attempts: int = 2,
    ) -> httpx.Response:
        last_error: Exception | None = None
        for attempt in range(attempts):
            is_last = attempt == attempts - 1
            try:
                response = await self._http().request(
                    method,
                    url,
                    headers=self._headers,
                    json=json_body,
                    timeout=request_timeout
                    if request_timeout is not None
                    else self.config.RUNPOD_TIMEOUT_SECONDS,
                )
            except (httpx.ConnectError, httpx.ConnectTimeout, httpx.PoolTimeout) as exc:
                last_error = exc
                if is_last:
                    raise GenerationProviderError("RunPod request failed") from exc
                await asyncio.sleep(_SUBMIT_RETRY_DELAY_SECONDS * (attempt + 1))
                continue
            except httpx.TransportError as exc:
                # A read timeout/connection reset can mean the job was already
                # accepted. Never submit a second job in that ambiguous case.
                raise GenerationProviderError("RunPod request failed") from exc
            if response.status_code >= 500 and not is_last:
                await asyncio.sleep(_SUBMIT_RETRY_DELAY_SECONDS * (attempt + 1))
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
            request_timeout=self.config.RUNPOD_SUBMIT_TIMEOUT_SECONDS,
            attempts=_SUBMIT_ATTEMPTS,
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

    async def aclose(self) -> None:
        if self._owns_client and self._client is not None:
            client = self._client
            self._client = None
            await client.aclose()
