from domain.entities import LiveChannel
from ports.services import UserOwnedServiceInterface


class LiveChannelServiceInterface(UserOwnedServiceInterface[LiveChannel]):
    pass
