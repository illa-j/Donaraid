from typing import Any

import pytest
from botocore.exceptions import ClientError

from adapters.api.dependencies import storage as storage_dependencies
from adapters.settings import StorageSettings
from adapters.storage import S3ObjectStorage
from domain.exceptions import StorageError


class FakeBody:
    def __init__(self, data: bytes) -> None:
        self._data = data

    def read(self) -> bytes:
        return self._data


class FakeS3Client:
    def __init__(self, endpoint_url: str) -> None:
        self.endpoint_url = endpoint_url
        self.objects: dict[str, bytes] = {}
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.list_responses: list[dict[str, Any]] = []
        self.delete_result: dict[str, Any] = {}
        self.error: Exception | None = None

    def put_object(self, **kwargs: Any) -> dict[str, Any]:
        if self.error is not None:
            raise self.error
        self.calls.append(("put_object", kwargs))
        self.objects[kwargs["Key"]] = kwargs["Body"]
        return {}

    def get_object(self, **kwargs: Any) -> dict[str, Any]:
        if self.error is not None:
            raise self.error
        self.calls.append(("get_object", kwargs))
        key = kwargs["Key"]
        if key not in self.objects:
            raise ClientError(
                {"Error": {"Code": "NoSuchKey", "Message": "missing"}},
                "GetObject",
            )
        return {"Body": FakeBody(self.objects[key])}

    def list_objects_v2(self, **kwargs: Any) -> dict[str, Any]:
        if self.error is not None:
            raise self.error
        self.calls.append(("list_objects_v2", kwargs))
        return self.list_responses.pop(0)

    def delete_objects(self, **kwargs: Any) -> dict[str, Any]:
        if self.error is not None:
            raise self.error
        self.calls.append(("delete_objects", kwargs))
        for item in kwargs["Delete"]["Objects"]:
            self.objects.pop(item["Key"], None)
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
    )
    return S3ObjectStorage(config, client_factory=factory), clients


async def test_storage_puts_and_reads_bytes_with_internal_endpoint() -> None:
    storage, clients = make_storage()
    assert storage.public_url("generations/g/a.glb") == (
        "https://cdn.example/generations/g/a.glb"
    )
    stored = await storage.put_bytes(
        "generations/g/a.glb", b"glTFdata", content_type="model/gltf-binary"
    )
    assert stored.key == "generations/g/a.glb"
    assert stored.public_url == "https://cdn.example/generations/g/a.glb"
    internal = clients["http://minio:9000"]
    assert internal.calls[0] == (
        "put_object",
        {
            "Bucket": "donaraid",
            "Key": "generations/g/a.glb",
            "Body": b"glTFdata",
            "ContentType": "model/gltf-binary",
        },
    )
    assert await storage.get_bytes("generations/g/a.glb") == b"glTFdata"

    with pytest.raises(StorageError, match="Invalid storage key"):
        await storage.put_bytes(" ", b"x", content_type="text/plain")
    with pytest.raises(StorageError, match="Invalid storage key"):
        await storage.put_bytes("../x", b"x", content_type="text/plain")
    with pytest.raises(StorageError, match="Invalid storage key"):
        await storage.get_bytes("/absolute")
    with pytest.raises(StorageError, match="Could not read object"):
        await storage.get_bytes("missing.glb")

    internal.error = ClientError(
        {"Error": {"Code": "AccessDenied", "Message": "denied"}}, "PutObject"
    )
    with pytest.raises(StorageError, match="Could not store object"):
        await storage.put_bytes("k", b"x", content_type="text/plain")
    with pytest.raises(StorageError, match="Could not read object"):
        await storage.get_bytes("k")


def test_storage_key_from_url_and_public_url_without_base() -> None:
    storage, _clients = make_storage(public_base="", public_endpoint="")
    assert storage.public_url("users/u/a.png") == (
        "http://minio:9000/donaraid/users/u/a.png"
    )
    storage, _ = make_storage()
    assert (
        storage.key_from_url("https://cdn.example/generations/g/model.glb")
        == "generations/g/model.glb"
    )
    assert storage.key_from_url("https://other.example/donaraid/a/b.glb") == ("a/b.glb")
    assert storage.key_from_url("https://other.example/otherbucket/a.glb") is None
    assert storage.key_from_url("https://cdn.example/../secret") is None
    assert storage.key_from_url("https://cdn.example/") is None


async def test_storage_delete_prefix_pagination_and_errors() -> None:
    storage, clients = make_storage(public_base="", public_endpoint="")
    internal = clients["http://minio:9000"]
    internal.objects = {"users/u/a.png": b"a", "users/u/b.png": b"b"}
    internal.list_responses = [
        {
            "Contents": [{"Key": "users/u/a.png"}],
            "IsTruncated": True,
            "NextContinuationToken": "next",
        },
        {"Contents": [{"Key": "users/u/b.png"}], "IsTruncated": False},
    ]
    internal.delete_result = {}
    deleted = await storage.delete_prefix("users/u/")
    assert deleted == 2
    list_calls = [call for call in internal.calls if call[0] == "list_objects_v2"]
    assert list_calls[0][1]["Bucket"] == "donaraid"
    assert list_calls[1][1]["ContinuationToken"] == "next"
    assert await storage.delete_prefix("") == 0

    internal.list_responses = [
        {
            "Contents": [{"Key": "k"}],
            "IsTruncated": True,
            "NextContinuationToken": None,
        }
    ]
    internal.delete_result = {"Deleted": [{"Key": "k"}]}
    assert await storage.delete_prefix("k") == 1

    internal.error = ClientError(
        {"Error": {"Code": "AccessDenied", "Message": "denied"}}, "ListObjects"
    )
    with pytest.raises(StorageError, match="Could not delete objects"):
        await storage.delete_prefix("k")


def test_get_object_storage_dependency_is_cached() -> None:
    storage_dependencies.get_object_storage.cache_clear()
    try:
        first = storage_dependencies.get_object_storage()
        assert first is storage_dependencies.get_object_storage()
    finally:
        storage_dependencies.get_object_storage.cache_clear()
