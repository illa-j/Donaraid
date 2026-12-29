from abc import abstractmethod
from uuid import UUID

from domain.entities import LiveChannel
from domain.enums import LivePlatform
from ports.repositories.owned import UserOwnedRepositoryInterface


class LiveChannelRepositoryInterface(UserOwnedRepositoryInterface[LiveChannel]):
    @abstractmethod
    async def find_by_external_id(
        self, platform: LivePlatform, external_channel_id: str
    ) -> LiveChannel | None: ...
