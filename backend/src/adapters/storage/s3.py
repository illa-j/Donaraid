import asyncio
from collections.abc import Callable
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

from adapters.settings import StorageSettings, settings
from domain.exceptions import StorageError
from ports.services.object_storage import (
    ObjectStorageInterface,
    PresignedUpload,
)


class S3ClientProtocol(Protocol):
    def generate_presigned_url(
        self,
        ClientMethod: str,
        *,
        Params: dict[str, Any],
        ExpiresIn: int,
        HttpMethod: str | None = None,
    ) -> str: ...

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
    def __init__(
        self,
        storage: StorageSettings | None = None,
        client_factory: ClientFactory = _make_client,
    ) -> None:
        self.storage = storage or settings.STORAGE_SETTINGS
        self._public_client = client_factory(
            endpoint_url=self._public_endpoint(), storage=self.storage
        )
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

    async def presign_upload(
        self, *, key: str, content_type: str, size_bytes: int
    ) -> PresignedUpload:
        if not key.strip() or size_bytes <= 0:
            raise StorageError("Invalid upload parameters")
        ttl = self.storage.S3_PRESIGN_TTL_SECONDS
        try:
            url = await asyncio.to_thread(
                self._public_client.generate_presigned_url,
                "put_object",
                Params={
                    "Bucket": self.storage.S3_BUCKET,
                    "Key": key,
                    "ContentType": content_type,
                },
                ExpiresIn=ttl,
            )
        except (BotoCoreError, ClientError) as exc:
            raise StorageError("Could not sign upload URL") from exc
        return PresignedUpload(
            upload_url=url,
            method="PUT",
            headers={"Content-Type": content_type},
            key=key,
            public_url=self.public_url(key),
            expires_at=datetime.now(UTC) + timedelta(seconds=ttl),
        )

    async def presign_download(self, key: str) -> str:
        if not key.strip():
            raise StorageError("Storage key is required")
        try:
            url = await asyncio.to_thread(
                self._public_client.generate_presigned_url,
                "get_object",
                Params={"Bucket": self.storage.S3_BUCKET, "Key": key},
                ExpiresIn=self.storage.S3_PRESIGN_TTL_SECONDS,
            )
        except (BotoCoreError, ClientError) as exc:
            raise StorageError("Could not sign download URL") from exc
        return url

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
        try:
            return await asyncio.to_thread(self._delete_prefix_sync, prefix)
        except (BotoCoreError, ClientError) as exc:
            raise StorageError("Could not delete objects") from exc
