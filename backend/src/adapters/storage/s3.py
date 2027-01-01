import asyncio
from collections.abc import Callable
from typing import Any, Protocol
from urllib.parse import urlparse

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from adapters.settings import StorageSettings, settings
from domain.entities import StoredObject
from domain.exceptions import StorageError
from ports.services.object_storage import ObjectStorageInterface


class S3ClientProtocol(Protocol):
    def put_object(self, **kwargs: Any) -> dict[str, Any]: ...

    def get_object(self, **kwargs: Any) -> dict[str, Any]: ...

    def list_objects_v2(self, **kwargs: Any) -> dict[str, Any]: ...

    def delete_objects(self, **kwargs: Any) -> dict[str, Any]: ...


ClientFactory = Callable[..., S3ClientProtocol]


def _make_client(*, endpoint_url: str, storage: StorageSettings) -> S3ClientProtocol:
    client: Any = boto3.client(
        "s3",
        endpoint_url=endpoint_url,
        region_name=storage.S3_REGION,
        aws_access_key_id=storage.S3_ACCESS_KEY_ID,
        aws_secret_access_key=storage.S3_SECRET_ACCESS_KEY,
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )
    return client


class S3ObjectStorage(ObjectStorageInterface):
    """Backend-side MinIO client; internal endpoint is used for all I/O."""

    def __init__(
        self,
        storage: StorageSettings | None = None,
        client_factory: ClientFactory = _make_client,
    ) -> None:
        self.storage = storage or settings.STORAGE_SETTINGS
        self._internal_client = client_factory(
            endpoint_url=self.storage.S3_ENDPOINT_URL, storage=self.storage
        )

    def _public_endpoint(self) -> str:
        return self.storage.S3_PUBLIC_ENDPOINT_URL or self.storage.S3_ENDPOINT_URL

    def public_url(self, key: str) -> str:
        base = self.storage.S3_PUBLIC_BASE_URL.rstrip("/")
        if base:
            return f"{base}/{key}"
        endpoint = self._public_endpoint().rstrip("/")
        return f"{endpoint}/{self.storage.S3_BUCKET}/{key}"

    def key_from_url(self, url: str) -> str | None:
        parsed = urlparse(url)
        base = self.storage.S3_PUBLIC_BASE_URL.rstrip("/")
        if base and url.startswith(f"{base}/"):
            key = url[len(base) + 1 :]
            if not key or key.startswith("/") or ".." in key.split("/"):
                return None
            return key
        path = parsed.path.lstrip("/")
        bucket_prefix = f"{self.storage.S3_BUCKET}/"
        if path.startswith(bucket_prefix):
            key = path[len(bucket_prefix) :]
            return key if key and ".." not in key.split("/") else None
        return None

    async def put_bytes(
        self, key: str, data: bytes, *, content_type: str
    ) -> StoredObject:
        if not key.strip() or key.startswith("/") or ".." in key.split("/"):
            raise StorageError("Invalid storage key")
        try:
            await asyncio.to_thread(
                self._internal_client.put_object,
                Bucket=self.storage.S3_BUCKET,
                Key=key,
                Body=data,
                ContentType=content_type,
            )
        except (BotoCoreError, ClientError) as exc:
            raise StorageError("Could not store object") from exc
        return StoredObject(key=key, public_url=self.public_url(key))

    async def get_bytes(self, key: str) -> bytes:
        if not key.strip() or key.startswith("/") or ".." in key.split("/"):
            raise StorageError("Invalid storage key")
        try:
            response = await asyncio.to_thread(
                self._internal_client.get_object,
                Bucket=self.storage.S3_BUCKET,
                Key=key,
            )
            body = response["Body"]
            data: bytes = await asyncio.to_thread(body.read)
            return data
        except (BotoCoreError, ClientError, KeyError, AttributeError) as exc:
            raise StorageError("Could not read object") from exc

    def _delete_prefix_sync(self, prefix: str) -> int:
        deleted = 0
        continuation_token: str | None = None
        while True:
            kwargs: dict[str, Any] = {
                "Bucket": self.storage.S3_BUCKET,
                "Prefix": prefix,
            }
            if continuation_token:
                kwargs["ContinuationToken"] = continuation_token
            response = self._internal_client.list_objects_v2(**kwargs)
            objects = response.get("Contents") or []
            if objects:
                keys = [{"Key": item["Key"]} for item in objects]
                result = self._internal_client.delete_objects(
                    Bucket=self.storage.S3_BUCKET,
                    Delete={"Objects": keys, "Quiet": True},
                )
                deleted += len(result.get("Deleted") or keys)
            if not response.get("IsTruncated"):
                break
            continuation_token = response.get("NextContinuationToken")
            if not continuation_token:
                break
        return deleted

    async def delete_prefix(self, prefix: str) -> int:
        if not prefix.strip():
            return 0
        try:
            return await asyncio.to_thread(self._delete_prefix_sync, prefix)
        except (BotoCoreError, ClientError) as exc:
            raise StorageError("Could not delete objects") from exc
