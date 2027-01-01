import logging

from domain.entities import Generation
from domain.enums import GenerationStatus
from ports.services import GenerationDispatchQueueInterface

logger = logging.getLogger(__name__)


async def enqueue_pending_generation(
    queue: GenerationDispatchQueueInterface, generation: Generation
) -> None:
    if generation.status is not GenerationStatus.PENDING:
        return
    try:
        await queue.enqueue(generation.id)
    except Exception:
        logger.warning(
            "Could not enqueue generation %s; cron dispatch will pick it up",
            generation.id,
            exc_info=True,
        )
