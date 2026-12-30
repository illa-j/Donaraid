from domain.entities import LiveTrigger
from ports.services import UserOwnedServiceInterface


class LiveTriggerServiceInterface(UserOwnedServiceInterface[LiveTrigger]):
    pass
