from abc import ABC, abstractmethod
from dataclasses import dataclass


@dataclass
class ProviderJobStatus:
    job_id: str
    status: str
    output: dict[str, object] | None = None
    error: str | None = None
    progress: int | None = None


class GenerationProviderInterface(ABC):
    @abstractmethod
    async def submit(self, task: str, payload: dict[str, object]) -> str: ...

    @abstractmethod
    async def status(self, job_id: str) -> ProviderJobStatus: ...

    @abstractmethod
    async def cancel(self, job_id: str) -> bool: ...

    async def aclose(self) -> None:
        return None
