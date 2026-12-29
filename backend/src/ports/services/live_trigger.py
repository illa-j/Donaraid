from domain.entities import LiveTrigger
from ports.services.owned import UserOwnedServiceInterface


class LiveTriggerServiceInterface(UserOwnedServiceInterface[LiveTrigger]):
    pass
