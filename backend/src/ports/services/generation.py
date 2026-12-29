from domain.entities import Generation
from ports.services.owned import UserOwnedServiceInterface


class GenerationServiceInterface(UserOwnedServiceInterface[Generation]):
    pass
