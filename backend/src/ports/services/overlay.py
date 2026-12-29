from domain.entities import Overlay
from ports.services.owned import UserOwnedServiceInterface


class OverlayServiceInterface(UserOwnedServiceInterface[Overlay]):
    pass
