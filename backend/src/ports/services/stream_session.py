from domain.entities import StreamSession
from ports.services import UserOwnedServiceInterface


class StreamSessionServiceInterface(UserOwnedServiceInterface[StreamSession]):
    pass
