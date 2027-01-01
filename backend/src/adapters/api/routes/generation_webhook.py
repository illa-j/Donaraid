from typing import Annotated

from fastapi import APIRouter, Depends, status

from adapters.api.dependencies import get_generation_pipeline_service
from adapters.api.dependencies.webhook import verify_runpod_webhook_secret
from adapters.api.schemas.api.webhook import RunPodWebhookSchema
from domain.services.generation_pipeline import GenerationPipelineService

router = APIRouter(prefix="/webhooks", tags=["webhooks"])


@router.post(
    "/runpod",
    status_code=status.HTTP_202_ACCEPTED,
    dependencies=[Depends(verify_runpod_webhook_secret)],
)
async def runpod_webhook(
    payload: RunPodWebhookSchema,
    service: Annotated[
        GenerationPipelineService, Depends(get_generation_pipeline_service)
    ],
) -> dict[str, str]:
    result = await service.sync_job(payload.runpod_job_id)
    return {"status": "processed" if result is not None else "ignored"}
