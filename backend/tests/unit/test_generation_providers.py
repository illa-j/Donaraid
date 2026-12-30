from typing import Any

import httpx
import pytest

from adapters.runpod import RunPodGenerationProvider
from adapters.settings import GenerationSettings
from adapters.tencent3d import TencentHy3D36Client
from domain.exceptions import GenerationProviderError


def make_config(**overrides: Any) -> GenerationSettings:
    defaults: dict[str, Any] = {
        "RUNPOD_API_KEY": "rp-key",
        "RUNPOD_ENDPOINT_ID": "endpoint-1",
        "RUNPOD_API_BASE": "https://api.runpod.example/v2",
        "RUNPOD_TIMEOUT_SECONDS": 30,
        "HY3D_API_URL": "https://hy3d.example/generate",
        "HY3D_API_KEY": "hy-key",
        "HY3D_TIMEOUT_SECONDS": 30,
    }
    defaults.update(overrides)
    return GenerationSettings(**defaults)


def make_client(handler) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.MockTransport(handler))


async def test_runpod_submit_status_and_cancel() -> None:
    requests: list[httpx.Request] = []
    responses: list[httpx.Response] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return responses.pop(0)

    client = make_client(handler)
    provider = RunPodGenerationProvider(make_config(), client=client)
    responses.append(httpx.Response(200, json={"id": "job-1"}))
    job_id = await provider.submit(
        "character_generate", {"prompt": "Hero", "image_url": "https://x/y.png"}
    )
    assert job_id == "job-1"
    assert str(requests[0].url) == "https://api.runpod.example/v2/endpoint-1/run"
    assert requests[0].headers["authorization"] == "Bearer rp-key"
    assert requests[0].read().find(b'"task": "character_generate"') >= 0 or (
        b"character_generate" in requests[0].content
    )

    responses.extend(
        [
            httpx.Response(
                200,
                json={
                    "status": "IN_QUEUE",
                    "progress": 10,
                },
            ),
            httpx.Response(
                200,
                json={
                    "status": "IN_PROGRESS",
                    "progress": 55,
                },
            ),
            httpx.Response(
                200,
                json={
                    "status": "COMPLETED",
                    "output": {"model_glb_url": "https://x/model.glb"},
                },
            ),
            httpx.Response(
                200,
                json={"status": "FAILED", "error": "boom"},
            ),
            httpx.Response(
                200,
                json={
                    "status": "CANCELLED",
                },
            ),
            httpx.Response(
                200,
                json={
                    "status": "TIMED_OUT",
                },
            ),
            httpx.Response(
                200,
                json={
                    "status": "WEIRD",
                    "progress": 500,
                },
            ),
            httpx.Response(200, json={"status": None}),
            httpx.Response(200, json={"id": "job-1"}),
            httpx.Response(200, json=["not-dict"]),
        ]
    )
    assert (await provider.status("job-1")).status == "in_queue"
    assert (await provider.status("job-1")).status == "in_progress"
    completed = await provider.status("job-1")
    assert completed.status == "completed"
    assert completed.output == {"model_glb_url": "https://x/model.glb"}
    failed = await provider.status("job-1")
    assert failed.status == "failed"
    assert failed.error == "boom"
    assert (await provider.status("job-1")).status == "cancelled"
    assert (await provider.status("job-1")).status == "timed_out"
    weird = await provider.status("job-1")
    assert weird.status == "weird"
    assert weird.progress is None
    null_status = await provider.status("job-1")
    assert null_status.status == "unknown"
    assert null_status.output is None

    responses.clear()
    responses.extend(
        [httpx.Response(200, json={"status": "CANCELLED"}), httpx.Response(500)]
    )
    assert await provider.cancel("job-1") is True
    assert await provider.cancel("job-1") is False

    await provider.aclose()
    assert provider._client is client
    await client.aclose()


async def test_runpod_error_paths_and_owned_client_lifecycle() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.path.endswith("/run"):
            return httpx.Response(500, text="nope")
        if "/status/" in request.url.path:
            return httpx.Response(200, text="not-json")
        raise AssertionError("unexpected request")

    client = make_client(handler)
    provider = RunPodGenerationProvider(make_config(), client=client)
    with pytest.raises(GenerationProviderError):
        await provider.submit("t", {})
    with pytest.raises(GenerationProviderError):
        await provider.status("job")

    # Invalid status payloads and transport errors.
    bad_status_client = make_client(lambda request: httpx.Response(200, json=["bad"]))
    provider_bad = RunPodGenerationProvider(make_config(), client=bad_status_client)
    with pytest.raises(GenerationProviderError):
        await provider_bad.status("job")

    def bad_json_status(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="not-json")

    provider_json = RunPodGenerationProvider(
        make_config(), client=make_client(bad_json_status)
    )
    with pytest.raises(GenerationProviderError):
        await provider_json.status("job")

    provider_status_error = RunPodGenerationProvider(
        make_config(),
        client=make_client(lambda request: httpx.Response(502)),
    )
    with pytest.raises(GenerationProviderError):
        await provider_status_error.status("job")

    def network_error(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    provider_offline = RunPodGenerationProvider(
        make_config(), client=make_client(network_error)
    )
    with pytest.raises(GenerationProviderError):
        await provider_offline.submit("t", {})
    with pytest.raises(GenerationProviderError):
        await provider_offline.status("job")
    assert await provider_offline.cancel("job") is False

    unconfigured = RunPodGenerationProvider(make_config(RUNPOD_ENDPOINT_ID=""))
    with pytest.raises(GenerationProviderError):
        await unconfigured.submit("t", {})
    with pytest.raises(GenerationProviderError):
        await unconfigured.status("job")
    with pytest.raises(GenerationProviderError):
        await unconfigured.cancel("job")

    # Missing job id / invalid JSON responses on submit.
    provider_no_id = RunPodGenerationProvider(
        make_config(),
        client=make_client(lambda request: httpx.Response(200, json={})),
    )
    with pytest.raises(GenerationProviderError):
        await provider_no_id.submit("t", {})
    provider_bad_submit = RunPodGenerationProvider(
        make_config(),
        client=make_client(lambda request: httpx.Response(200, text="bad")),
    )
    with pytest.raises(GenerationProviderError):
        await provider_bad_submit.submit("t", {})
    provider_no_id2 = RunPodGenerationProvider(
        make_config(),
        client=make_client(lambda request: httpx.Response(200, json=["bad"])),
    )
    with pytest.raises(GenerationProviderError):
        await provider_no_id2.submit("t", {})

    closed: list[str] = []

    class FakeOwnedClient:
        async def post(self, *args: Any, **kwargs: Any) -> None:
            return None

        async def aclose(self) -> None:
            closed.append("closed")

    import adapters.runpod.client as runpod_module

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(
        runpod_module.httpx,
        "AsyncClient",
        lambda **kwargs: FakeOwnedClient(),
    )
    owned = RunPodGenerationProvider(make_config())
    assert owned._http() is owned._http()
    await owned.aclose()
    assert closed == ["closed"]
    owned._client = None
    await owned.aclose()
    monkeypatch.undo()
    await client.aclose()
    await bad_status_client.aclose()
    if provider_json._client is not None:
        await provider_json._client.aclose()


async def test_tencent_hy3d_generate_and_errors() -> None:
    requests: list[httpx.Request] = []
    response_queue: list[httpx.Response] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests.append(request)
        return response_queue.pop(0)

    client = make_client(handler)
    provider = TencentHy3D36Client(make_config(), client=client)
    response_queue.append(
        httpx.Response(
            200,
            json={
                "static_glb_url": "https://x/static.glb",
                "preview_url": "https://x/preview.png",
                "metadata": {"faces": 48000},
            },
        )
    )
    assets = await provider.generate(
        prompt="Hero", image_url="https://x/ref.png", seed=7
    )
    assert assets.static_glb_url == "https://x/static.glb"
    assert assets.preview_url == "https://x/preview.png"
    assert assets.metadata == {"faces": 48000}
    assert str(requests[0].url) == "https://hy3d.example/generate"
    assert requests[0].headers["authorization"] == "Bearer hy-key"

    response_queue.extend(
        [
            httpx.Response(500),
            httpx.Response(200, text="bad"),
            httpx.Response(200, json=["bad"]),
            httpx.Response(200, json={"preview_url": "https://x/p.png"}),
            httpx.Response(
                200,
                json={
                    "static_glb_url": "https://x/static.glb",
                    "preview_url": None,
                },
            ),
        ]
    )
    with pytest.raises(GenerationProviderError):
        await provider.generate(prompt="Hero", image_url="https://x/ref.png", seed=1)
    with pytest.raises(GenerationProviderError):
        await provider.generate(prompt="Hero", image_url="https://x/ref.png", seed=1)
    with pytest.raises(GenerationProviderError):
        await provider.generate(prompt="Hero", image_url="https://x/ref.png", seed=1)
    with pytest.raises(GenerationProviderError):
        await provider.generate(prompt="Hero", image_url="https://x/ref.png", seed=1)
    fallback = await provider.generate(
        prompt="Hero", image_url="https://x/ref.png", seed=1
    )
    assert fallback.preview_url is None
    assert fallback.metadata == {}

    def network_error(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("down", request=request)

    offline = TencentHy3D36Client(make_config(), client=make_client(network_error))
    with pytest.raises(GenerationProviderError):
        await offline.generate(prompt="Hero", image_url="https://x/ref.png", seed=1)

    unconfigured = TencentHy3D36Client(make_config(HY3D_API_URL=""))
    with pytest.raises(GenerationProviderError):
        await unconfigured.generate(
            prompt="Hero", image_url="https://x/ref.png", seed=1
        )

    import adapters.tencent3d.client as tencent_module

    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(tencent_module.httpx, "AsyncClient", lambda **kwargs: client)
    owned = TencentHy3D36Client(make_config())
    assert owned._http() is client
    await owned.aclose()
    closed_marker = client.is_closed
    assert closed_marker is True
    monkeypatch.undo()
