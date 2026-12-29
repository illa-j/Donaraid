from abc import abstractmethod
from uuid import UUID

from domain.entities import LiveChannel
from domain.enums import LivePlatform
from ports.repositories.crud import CrudRepositoryInterface


class LiveChannelRepositoryInterface(CrudRepositoryInterface[LiveChannel]):
    @abstractmethod
    async def find_by_external_id(
        self, platform: LivePlatform, external_channel_id: str
    ) -> LiveChannel | None: ...

    @abstractmethod
    async def find_by_id_for_user(
        self, channel_id: UUID, user_id: UUID
    ) -> LiveChannel | None: ...

    @abstractmethod
    async def list_by_user(
        self, user_id: UUID, skip: int = 0, limit: int = 100
    ) -> list[LiveChannel]: ...
