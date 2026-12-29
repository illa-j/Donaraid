from domain.entities import LiveChannel
from ports.services.owned import UserOwnedServiceInterface


class LiveChannelServiceInterface(UserOwnedServiceInterface[LiveChannel]):
    pass
