from domain.entities import StreamSession
from ports.services.owned import UserOwnedServiceInterface


class StreamSessionServiceInterface(UserOwnedServiceInterface[StreamSession]):
    pass
