from datetime import UTC, datetime, timedelta
from typing import Any

import pytest

from adapters.api.dependencies import storage as storage_dependencies
from adapters.settings import StorageSettings
from adapters.storage import S3ObjectStorage
from domain.exceptions import StorageError


class FakeS3Client:
    def __init__(self, endpoint_url: str) -> None:
        self.endpoint_url = endpoint_url
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.list_responses: list[dict[str, Any]] = []
        self.delete_result: dict[str, Any] = {}

    def generate_presigned_url(
        self,
        ClientMethod: str,
        *,
        Params: dict[str, Any],
        ExpiresIn: int,
        HttpMethod: str | None = None,
    ) -> str:
        self.calls.append((ClientMethod, {"params": Params, "expires": ExpiresIn}))
        return f"{self.endpoint_url}/{ClientMethod}/{Params['Key']}?expires={ExpiresIn}"

    def list_objects_v2(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(("list_objects_v2", kwargs))
        return self.list_responses.pop(0)

    def delete_objects(self, **kwargs: Any) -> dict[str, Any]:
        self.calls.append(("delete_objects", kwargs))
        return self.delete_result


def make_storage(
    *,
    public_base: str = "https://cdn.example",
    public_endpoint: str = "https://storage.example",
) -> tuple[S3ObjectStorage, dict[str, FakeS3Client]]:
    clients: dict[str, FakeS3Client] = {}

    def factory(*, endpoint_url: str, storage: StorageSettings) -> FakeS3Client:
        client = FakeS3Client(endpoint_url)
        clients[endpoint_url] = client
        return client

    config = StorageSettings(
        S3_ENDPOINT_URL="http://minio:9000",
        S3_PUBLIC_ENDPOINT_URL=public_endpoint,
        S3_BUCKET="donaraid",
        S3_PUBLIC_BASE_URL=public_base,
        S3_ACCESS_KEY_ID="key",
        S3_SECRET_ACCESS_KEY="secret",
        S3_PRESIGN_TTL_SECONDS=300,
        S3_MAX_UPLOAD_BYTES=1024,
    )
    return S3ObjectStorage(config, client_factory=factory), clients


async def test_storage_presigns_upload_and_download() -> None:
    storage, clients = make_storage()
    assert storage.public_url("users/u/a.png") == "https://cdn.example/users/u/a.png"
    before = datetime.now(UTC)
    upload = await storage.presign_upload(
        key="users/u/a.png", content_type="image/png", size_bytes=10
    )
    assert upload.method == "PUT"
    assert upload.key == "users/u/a.png"
    assert upload.headers == {"Content-Type": "image/png"}
    assert upload.public_url == "https://cdn.example/users/u/a.png"
    assert upload.upload_url.startswith(
        "https://storage.example/put_object/users/u/a.png"
    )
    assert upload.expires_at >= before + timedelta(seconds=290)
    public_client = clients["https://storage.example"]
    operation, payload = public_client.calls[0]
    assert operation == "put_object"
    assert payload["params"] == {
        "Bucket": "donaraid",
        "Key": "users/u/a.png",
        "ContentType": "image/png",
    }
    assert payload["expires"] == 300

    download = await storage.presign_download("users/u/a.png")
    assert "get_object/users/u/a.png" in download
    assert public_client.calls[1][0] == "get_object"

    with pytest.raises(StorageError, match="Invalid upload parameters"):
        await storage.presign_upload(key=" ", content_type="image/png", size_bytes=10)
    with pytest.raises(StorageError, match="Invalid upload parameters"):
        await storage.presign_upload(
            key="users/u/a.png", content_type="image/png", size_bytes=0
        )
    with pytest.raises(StorageError, match="Storage key is required"):
        await storage.presign_download(" ")


async def test_storage_public_url_without_base_and_delete_prefix() -> None:
    storage, clients = make_storage(public_base="", public_endpoint="")
    assert storage.public_url("users/u/a.png") == (
        "http://minio:9000/donaraid/users/u/a.png"
    )
    internal = clients["http://minio:9000"]
    internal.list_responses = [
        {
            "Contents": [{"Key": "users/u/a.png"}],
            "IsTruncated": True,
            "NextContinuationToken": "next",
        },
        {"Contents": [{"Key": "users/u/b.png"}], "IsTruncated": False},
        {"IsTruncated": True},
    ]
    # The third response is only reached if a continuation token is missing.
    internal.delete_result = {}
    deleted = await storage.delete_prefix("users/u/")
    assert deleted == 2
    list_calls = [call for call in internal.calls if call[0] == "list_objects_v2"]
    assert list_calls[0][1]["Bucket"] == "donaraid"
    assert list_calls[1][1]["ContinuationToken"] == "next"
    delete_calls = [call for call in internal.calls if call[0] == "delete_objects"]
    assert len(delete_calls) == 2

    # Delete response that reports deleted keys explicitly.
    internal.list_responses = [
        {"Contents": [{"Key": "users/u/c.png"}], "IsTruncated": False}
    ]
    internal.delete_result = {"Deleted": [{"Key": "users/u/c.png"}]}
    assert await storage.delete_prefix("users/u/") == 1


async def test_delete_prefix_handles_truncated_without_token() -> None:
    storage, clients = make_storage()
    internal = clients["https://storage.example"]
    # No public endpoint configured means both clients share the same endpoint.
    storage, clients = make_storage(public_endpoint="")
    internal = clients["http://minio:9000"]
    internal.list_responses = [
        {
            "Contents": [{"Key": "k"}],
            "IsTruncated": True,
            "NextContinuationToken": None,
        }
    ]
    internal.delete_result = {"Deleted": [{"Key": "k"}]}
    assert await storage.delete_prefix("k") == 1


def test_get_object_storage_dependency_is_cached() -> None:
    storage_dependencies.get_object_storage.cache_clear()
    try:
        first = storage_dependencies.get_object_storage()
        assert first is storage_dependencies.get_object_storage()
    finally:
        storage_dependencies.get_object_storage.cache_clear()
