from domain.entities import LiveEvent
from domain.services.crud import CrudService
from ports.repositories import LiveEventRepositoryInterface
from ports.services import LiveEventServiceInterface


class LiveEventService(CrudService[LiveEvent], LiveEventServiceInterface):
    repository: LiveEventRepositoryInterface
