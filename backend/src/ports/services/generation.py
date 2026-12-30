from domain.entities import Generation
from ports.services import UserOwnedServiceInterface


class GenerationServiceInterface(UserOwnedServiceInterface[Generation]):
    pass
