from domain.entities import LiveEvent
from ports.services.crud import CrudServiceInterface


class LiveEventServiceInterface(CrudServiceInterface[LiveEvent]):
    pass
