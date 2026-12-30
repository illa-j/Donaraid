import asyncio
import contextlib
import json
from typing import Annotated, Any
from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    Query,
    WebSocket,
    WebSocketDisconnect,
)
from starlette.websockets import WebSocketState

from adapters.api.dependencies import (
    domain_error_to_http,
    get_animation_service,
    get_character_service,
    get_collection_service,
    get_overlay_action_service,
    get_overlay_service,
)
from adapters.api.dependencies.live import get_overlay_hub
from adapters.api.security import optional_guard_websocket
from adapters.realtime import OverlayRealtimeHub
from adapters.schemas.api import (
    AnimationSchema,
    CharacterSchema,
    CollectionSchema,
    PublicCollectionSchema,
    PublicOverlaySchema,
)
from domain.entities import Animation, Character, Collection, OverlayAction
from domain.exceptions import DomainError
from ports.services import (
    AnimationServiceInterface,
    CharacterServiceInterface,
    CollectionServiceInterface,
    OverlayActionServiceInterface,
    OverlayServiceInterface,
)

router = APIRouter(prefix="/public", tags=["public"])


@router.get("/characters", response_model=list[CharacterSchema])
async def list_public_characters(
    service: Annotated[CharacterServiceInterface, Depends(get_character_service)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[Character]:
    try:
        return await service.list_public(skip=skip, limit=limit)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/characters/{character_id}", response_model=CharacterSchema)
async def get_public_character(
    character_id: UUID,
    service: Annotated[CharacterServiceInterface, Depends(get_character_service)],
) -> Character:
    try:
        return await service.get_public(character_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get(
    "/characters/{character_id}/animations",
    response_model=list[AnimationSchema],
)
async def list_public_character_animations(
    character_id: UUID,
    service: Annotated[AnimationServiceInterface, Depends(get_animation_service)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[Animation]:
    try:
        return await service.list_public_by_character(
            character_id, skip=skip, limit=limit
        )
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/animations/{animation_id}", response_model=AnimationSchema)
async def get_public_animation(
    animation_id: UUID,
    service: Annotated[AnimationServiceInterface, Depends(get_animation_service)],
) -> Animation:
    try:
        return await service.get_public(animation_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/collections", response_model=list[CollectionSchema])
async def list_public_collections(
    service: Annotated[CollectionServiceInterface, Depends(get_collection_service)],
    skip: Annotated[int, Query(ge=0)] = 0,
    limit: Annotated[int, Query(ge=1, le=500)] = 100,
) -> list[Collection]:
    try:
        return await service.list_public(skip=skip, limit=limit)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc


@router.get("/collections/{collection_id}", response_model=PublicCollectionSchema)
async def get_public_collection(
    collection_id: UUID,
    service: Annotated[CollectionServiceInterface, Depends(get_collection_service)],
) -> PublicCollectionSchema:
    try:
        collection = await service.get_public(collection_id)
        characters = await service.list_public_characters(collection_id)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return PublicCollectionSchema(
        id=collection.id,
        user_id=collection.user_id,
        name=collection.name,
        description=collection.description,
        is_public=collection.is_public,
        character_ids=[character.id for character in characters],
        created_at=collection.created_at,
        updated_at=collection.updated_at,
        characters=[
            CharacterSchema.model_validate(character) for character in characters
        ],
    )


@router.get("/overlays/{token}", response_model=PublicOverlaySchema)
async def get_public_overlay(
    token: str,
    service: Annotated[OverlayServiceInterface, Depends(get_overlay_service)],
) -> PublicOverlaySchema:
    try:
        overlay, character, animations = await service.get_public(token)
    except DomainError as exc:
        raise domain_error_to_http(exc) from exc
    return PublicOverlaySchema(
        id=overlay.id,
        character_id=overlay.character_id,
        channel_id=overlay.channel_id,
        is_active=overlay.is_active,
        character=CharacterSchema.model_validate(character),
        animations=[
            AnimationSchema.model_validate(animation) for animation in animations
        ],
    )


_active_overlay_sockets: dict[UUID, WebSocket] = {}
_WS_POLL_INTERVAL_SECONDS = 1.0
_MAX_WS_MESSAGE_LENGTH = 4096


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
    action_service: OverlayActionServiceInterface,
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
        await action_service.acknowledge(overlay_id, action_id)
        return action_id
    return None


async def _websocket_reader(
    websocket: WebSocket,
    queue: asyncio.Queue[tuple[str, str | None]],
) -> None:
    try:
        while True:
            raw = await websocket.receive_text()
            if len(raw) > _MAX_WS_MESSAGE_LENGTH:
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


@router.websocket("/overlays/{token}/ws")
async def overlay_websocket(
    websocket: WebSocket,
    token: str,
    service: Annotated[OverlayServiceInterface, Depends(get_overlay_service)],
    action_service: Annotated[
        OverlayActionServiceInterface, Depends(get_overlay_action_service)
    ],
    hub: Annotated[OverlayRealtimeHub | None, Depends(get_overlay_hub)],
    _: Annotated[None, Depends(optional_guard_websocket)],
) -> None:
    try:
        overlay, character, animations = await service.get_public(token)
    except DomainError:
        await websocket.close(code=1008)
        return

    notified = hub.subscribe(overlay.id) if hub is not None else None
    await websocket.accept()
    incoming: asyncio.Queue[tuple[str, str | None]] = asyncio.Queue()
    reader_task = asyncio.create_task(_websocket_reader(websocket, incoming))
    previous = _active_overlay_sockets.get(overlay.id)
    _active_overlay_sockets[overlay.id] = websocket
    if previous is not None and previous is not websocket:
        with contextlib.suppress(Exception):
            await previous.close(code=4001)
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
                "protocol_version": 1,
                "overlay": snapshot,
            }
        )
        while websocket.client_state is WebSocketState.CONNECTED:
            action = await action_service.next_action(overlay.id)
            if action is not None:
                await websocket.send_json(_action_payload(action, animations))
                while websocket.client_state is WebSocketState.CONNECTED:
                    kind, raw = await incoming.get()
                    if kind == "disconnect":
                        return
                    message = _parse_ws_message(raw or "")
                    acknowledged = await _handle_ws_message(
                        websocket, overlay.id, action_service, message
                    )
                    if acknowledged == action.id:
                        break
                continue

            if notified is not None:
                kind, raw = await _wait_for_ws_activity(
                    incoming, notified, _WS_POLL_INTERVAL_SECONDS
                )
            else:
                try:
                    kind, raw = await asyncio.wait_for(
                        incoming.get(),
                        timeout=_WS_POLL_INTERVAL_SECONDS,
                    )
                except TimeoutError:
                    kind, raw = "timeout", None
            if kind == "disconnect":
                return
            if kind == "message":
                message = _parse_ws_message(raw or "")
                await _handle_ws_message(websocket, overlay.id, action_service, message)
                continue
            try:
                await service.get_public(token)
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
        if _active_overlay_sockets.get(overlay.id) is websocket:
            _active_overlay_sockets.pop(overlay.id, None)
