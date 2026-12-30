from abc import ABC, abstractmethod
from dataclasses import dataclass, field


@dataclass
class CharacterSourceAssets:
    static_glb_url: str
    preview_url: str | None = None
    metadata: dict[str, object] = field(default_factory=dict)


class CharacterModelProviderInterface(ABC):
    @abstractmethod
    async def generate(
        self, *, prompt: str, image_url: str, seed: int
    ) -> CharacterSourceAssets: ...

    async def aclose(self) -> None:
        return None
