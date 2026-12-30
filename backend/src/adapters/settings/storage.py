from adapters.settings import BaseAppSettings
from domain.upload_policy import MAX_IMAGE_UPLOAD_BYTES


class StorageSettings(BaseAppSettings):
    S3_ENDPOINT_URL: str = "http://minio:9000"
    S3_PUBLIC_ENDPOINT_URL: str = ""
    S3_BUCKET: str = "donaraid"
    S3_REGION: str = "us-east-1"
    S3_ACCESS_KEY_ID: str = ""
    S3_SECRET_ACCESS_KEY: str = ""
    S3_PUBLIC_BASE_URL: str = ""
    S3_PRESIGN_TTL_SECONDS: int = 900
    S3_MAX_UPLOAD_BYTES: int = MAX_IMAGE_UPLOAD_BYTES
