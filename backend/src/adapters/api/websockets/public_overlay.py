import asyncio
import contextlib
import json
from typing import Any
from uuid import UUID

from fastapi import WebSocket, WebSocketDisconnect
from starlette.websockets import WebSocketState

from adapters.api.schemas.api import (
    AnimationSchema,
    CharacterSchema,
    PublicOverlaySchema,
)
from adapters.api.websockets.constants import (
    PUBLIC_OVERLAY_PROTOCOL_VERSION,
    PUBLIC_OVERLAY_WS_MAX_MESSAGE_LENGTH,
)
from adapters.redis import OverlayRealtimeHub
from adapters.settings import settings
from domain.entities import Animation, OverlayAction
from domain.exceptions import DomainError
from ports.services import OverlaySocketBackendInterface


class OverlaySocketRegistry:
    def __init__(self) -> None:
        self._active: dict[UUID, WebSocket] = {}

    def register(self, overlay_id: UUID, websocket: WebSocket) -> WebSocket | None:
        previous = self._active.get(overlay_id)
        self._active[overlay_id] = websocket
        return previous

    def unregister(self, overlay_id: UUID, websocket: WebSocket) -> None:
        if self._active.get(overlay_id) is websocket:
            self._active.pop(overlay_id, None)


_overlay_sockets = OverlaySocketRegistry()


def _action_payload(
    action: OverlayAction, animations: list[Animation]
) -> dict[str, Any]:
    animation = next(
        (item for item in animations if item.id == action.animation_id),
        None,
    )
    return {
        "type": "action",
        "action": {
            "action_id": str(action.id),
            "animation_id": (str(action.animation_id) if action.animation_id else None),
            "line": action.line,
            "duration_ms": animation.duration_ms if animation else None,
            "priority": action.priority,
            "expires_at": (
                action.expires_at.isoformat() if action.expires_at else None
            ),
        },
    }


def _parse_ws_message(raw: str) -> dict[str, Any] | None:
    if raw == "ping":
        return {"type": "ping"}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


async def _handle_ws_message(
    websocket: WebSocket,
    overlay_id: UUID,
    backend: OverlaySocketBackendInterface,
    message: dict[str, Any] | None,
) -> UUID | None:
    if message is None:
        return None
    message_type = message.get("type")
    if message_type == "ping":
        await websocket.send_json({"type": "pong"})
        return None
    if message_type == "ack":
        raw_action_id = message.get("action_id")
        try:
            action_id = UUID(str(raw_action_id))
        except TypeError, ValueError:
            await websocket.send_json({"type": "error", "code": "invalid_action_id"})
            return None
        await backend.acknowledge(overlay_id, action_id)
        return action_id
    return None


async def _websocket_reader(
    websocket: WebSocket,
    queue: asyncio.Queue[tuple[str, str | None]],
) -> None:
    try:
        while True:
            raw = await websocket.receive_text()
            if len(raw) > PUBLIC_OVERLAY_WS_MAX_MESSAGE_LENGTH:
                with contextlib.suppress(Exception):
                    await websocket.close(code=1009)
                await queue.put(("disconnect", None))
                return
            await queue.put(("message", raw))
    except WebSocketDisconnect:
        await queue.put(("disconnect", None))
    except Exception:
        await queue.put(("disconnect", None))


async def _wait_for_ws_activity(
    incoming: asyncio.Queue[tuple[str, str | None]],
    notified: asyncio.Event,
    interval_seconds: float,
) -> tuple[str, str | None]:
    incoming_task = asyncio.create_task(incoming.get())
    notification_task = asyncio.create_task(notified.wait())
    try:
        done, _pending = await asyncio.wait(
            {incoming_task, notification_task},
            timeout=interval_seconds,
            return_when=asyncio.FIRST_COMPLETED,
        )
    finally:
        for task in (incoming_task, notification_task):
            if not task.done():
                task.cancel()
        await asyncio.gather(incoming_task, notification_task, return_exceptions=True)
    if incoming_task in done:
        return incoming_task.result()
    if notification_task in done:
        notified.clear()
        return ("notified", None)
    return ("timeout", None)


async def serve_public_overlay_websocket(
    websocket: WebSocket,
    token: str,
    backend: OverlaySocketBackendInterface,
    hub: OverlayRealtimeHub | None,
) -> None:
    try:
        overlay, character, animations = await backend.load_public(token)
    except DomainError:
        await websocket.close(code=1008)
        return

    notified = hub.subscribe(overlay.id) if hub is not None else None
    await websocket.accept()
    incoming: asyncio.Queue[tuple[str, str | None]] = asyncio.Queue()
    reader_task = asyncio.create_task(_websocket_reader(websocket, incoming))
    previous = _overlay_sockets.register(overlay.id, websocket)
    if previous is not None and previous is not websocket:
        with contextlib.suppress(Exception):
            await previous.close(code=4001)
    poll_interval = settings.MAINTENANCE_SETTINGS.OVERLAY_WS_POLL_INTERVAL_SECONDS
    snapshot = PublicOverlaySchema(
        id=overlay.id,
        character_id=overlay.character_id,
        channel_id=overlay.channel_id,
        is_active=overlay.is_active,
        character=CharacterSchema.model_validate(character),
        animations=[
            AnimationSchema.model_validate(animation) for animation in animations
        ],
    ).model_dump(mode="json")
    try:
        await websocket.send_json(
            {
                "type": "snapshot",
                "protocol_version": PUBLIC_OVERLAY_PROTOCOL_VERSION,
                "overlay": snapshot,
            }
        )
        while websocket.client_state is WebSocketState.CONNECTED:
            action = await backend.next_action(overlay.id)
            if action is not None:
                await websocket.send_json(_action_payload(action, animations))
                while websocket.client_state is WebSocketState.CONNECTED:
                    kind, raw = await incoming.get()
                    if kind == "disconnect":
                        return
                    message = _parse_ws_message(raw or "")
                    acknowledged = await _handle_ws_message(
                        websocket, overlay.id, backend, message
                    )
                    if acknowledged == action.id:
                        break
                continue

            if notified is not None:
                kind, raw = await _wait_for_ws_activity(
                    incoming, notified, poll_interval
                )
            else:
                try:
                    kind, raw = await asyncio.wait_for(
                        incoming.get(),
                        timeout=poll_interval,
                    )
                except TimeoutError:
                    kind, raw = "timeout", None
            if kind == "disconnect":
                return
            if kind == "message":
                message = _parse_ws_message(raw or "")
                await _handle_ws_message(websocket, overlay.id, backend, message)
                continue
            try:
                await backend.load_public(token)
            except DomainError:
                await websocket.close(code=1008)
                return
    except WebSocketDisconnect:
        return
    finally:
        reader_task.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await reader_task
        if notified is not None and hub is not None:
            hub.unsubscribe(overlay.id, notified)
        _overlay_sockets.unregister(overlay.id, websocket)
