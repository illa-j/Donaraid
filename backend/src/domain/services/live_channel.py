from domain.entities import LiveChannel
from domain.services.owned import UserOwnedService
from ports.repositories import LiveChannelRepositoryInterface
from ports.services import LiveChannelServiceInterface


class LiveChannelService(
    UserOwnedService[LiveChannel], LiveChannelServiceInterface
):
    repository: LiveChannelRepositoryInterface
