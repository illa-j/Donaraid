import asyncio
from uuid import uuid7

from adapters.api.dependencies import live as live_dependencies
from adapters.realtime import OverlayRealtimeHub, overlay_notification_channel


class FakePubSub:
    def __init__(self, messages: list[dict] | None = None) -> None:
        self.queue: asyncio.Queue[dict] = asyncio.Queue()
        for message in messages or []:
            self.queue.put_nowait(message)
        self.pattern: str | None = None
        self.closed = False
        self.subscribed = asyncio.Event()

    async def psubscribe(self, pattern: str) -> None:
        self.pattern = pattern
        self.subscribed.set()

    async def get_message(self, **_kwargs) -> dict:
        return await self.queue.get()

    async def aclose(self) -> None:
        self.closed = True


class FakeRedis:
    def __init__(self, pubsub: FakePubSub) -> None:
        self.pubsub_instance = pubsub
        self.aclose_called = False

    def pubsub(self) -> FakePubSub:
        return self.pubsub_instance

    async def aclose(self) -> None:
        self.aclose_called = True


async def test_overlay_hub_delivers_matching_notifications_and_cleans_up() -> None:
    pubsub = FakePubSub()
    redis = FakeRedis(pubsub)
    hub = OverlayRealtimeHub(redis)  # type: ignore[arg-type]
    overlay_id = uuid7()
    event = hub.subscribe(overlay_id)
    await hub.start()
    await asyncio.wait_for(pubsub.subscribed.wait(), timeout=1)
    assert pubsub.pattern is not None
    assert pubsub.pattern.endswith(":actions")

    pubsub.queue.put_nowait(
        {
            "type": "pmessage",
            "channel": overlay_notification_channel(overlay_id),
        }
    )
    await asyncio.wait_for(event.wait(), timeout=1)
    assert event.is_set()
    hub.unsubscribe(overlay_id, event)
    hub.unsubscribe(overlay_id, event)
    event.clear()
    hub.notify_local(overlay_id)
    assert not event.is_set()

    invalid_event = hub.subscribe(overlay_id)
    pubsub.queue.put_nowait(
        {"type": "pmessage", "channel": "donaraid:overlay:bad:actions"}
    )
    pubsub.queue.put_nowait(
        {
            "type": "pmessage",
            "channel": overlay_notification_channel(overlay_id).encode(),
        }
    )
    await asyncio.wait_for(invalid_event.wait(), timeout=1)
    assert invalid_event.is_set()

    await hub.stop()
    assert pubsub.closed is True
    await hub.stop()


async def test_overlay_hub_dependency_start_stop_and_cache() -> None:
    hub = live_dependencies.get_overlay_hub()
    assert hub is live_dependencies.get_overlay_hub()
    try:
        await hub.start()
    finally:
        await live_dependencies.close_overlay_notifier()
    assert live_dependencies.get_overlay_hub.cache_info().currsize == 0
    assert live_dependencies.get_overlay_notifier.cache_info().currsize == 0
