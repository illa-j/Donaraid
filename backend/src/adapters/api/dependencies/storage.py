from functools import lru_cache

from adapters.storage import S3ObjectStorage
from ports.services import ObjectStorageInterface


@lru_cache
def get_object_storage() -> ObjectStorageInterface:
    return S3ObjectStorage()
