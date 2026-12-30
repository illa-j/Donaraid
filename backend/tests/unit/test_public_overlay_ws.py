from uuid import UUID, uuid7

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from adapters.api.dependencies import get_overlay_action_service, get_overlay_service
from adapters.api.routes import public_router
from domain.entities import Animation, Character, Overlay, OverlayAction
from domain.exceptions import NotFoundError


class FakeOverlayService:
    async def get_public(self, token: str):
        if token != "valid-token":
            raise NotFoundError("Overlay not found")
        user_id = uuid7()
        character = Character(
            id=uuid7(),
            user_id=user_id,
            name="Hero",
            model_url="https://cdn.example/model.glb",
        )
        overlay = Overlay(
            id=uuid7(),
            user_id=user_id,
            character_id=character.id,
            channel_id=uuid7(),
            token=token,
        )
        animation = Animation(
            id=uuid7(),
            character_id=character.id,
            name="Wave",
            file_url="https://cdn.example/wave.glb",
            duration_ms=1500,
        )
        return overlay, character, [animation]


class FakeActionService:
    def __init__(self, actions: list[OverlayAction] | None = None) -> None:
        self.actions = list(actions or [])
        self.acknowledged: list[UUID] = []

    async def next_action(self, overlay_id: UUID) -> OverlayAction | None:
        for action in self.actions:
            if action.id not in self.acknowledged:
                return action
        return None

    async def acknowledge(self, overlay_id: UUID, action_id: UUID) -> bool:
        self.acknowledged.append(action_id)
        return True


def _client(action_service: FakeActionService | None = None) -> TestClient:
    app = FastAPI()
    app.include_router(public_router, prefix="/api/v1")
    app.dependency_overrides[get_overlay_service] = lambda: FakeOverlayService()
    app.dependency_overrides[get_overlay_action_service] = lambda: (
        action_service or FakeActionService()
    )
    return TestClient(app)


def test_public_overlay_websocket_snapshot_ping_and_action_ack() -> None:
    action_service = FakeActionService()
    overlay_id = uuid7()
    action = OverlayAction(
        id=uuid7(),
        overlay_id=overlay_id,
        event_id=uuid7(),
        trigger_id=uuid7(),
        animation_id=None,
        line="Hello!",
    )
    action_service.actions.append(action)
    with (
        _client(action_service) as client,
        client.websocket_connect("/api/v1/public/overlays/valid-token/ws") as websocket,
    ):
        snapshot = websocket.receive_json()
        assert snapshot["type"] == "snapshot"
        assert snapshot["protocol_version"] == 1
        assert snapshot["overlay"]["character"]["name"] == "Hero"
        assert len(snapshot["overlay"]["animations"]) == 1
        assert snapshot["overlay"]["channel_id"] is not None
        action_message = websocket.receive_json()
        assert action_message["type"] == "action"
        assert action_message["action"]["action_id"] == str(action.id)
        assert action_message["action"]["line"] == "Hello!"
        assert action_message["action"]["animation_id"] is None

        websocket.send_text('{"type":"ack","action_id":"not-a-uuid"}')
        error = websocket.receive_json()
        assert error == {"type": "error", "code": "invalid_action_id"}
        websocket.send_text('{"type":"ack","action_id":"' + str(action.id) + '"}')
        websocket.send_text("ping")
        assert websocket.receive_json() == {"type": "pong"}
        assert action_service.acknowledged == [action.id]


def test_public_overlay_websocket_rejects_unknown_token() -> None:
    with _client() as client:
        with (
            pytest.raises(WebSocketDisconnect) as exc_info,
            client.websocket_connect(
                "/api/v1/public/overlays/bad-token/ws"
            ) as websocket,
        ):
            websocket.receive_json()
        assert exc_info.value.code == 1008


def test_public_overlay_websocket_rejects_oversized_message() -> None:
    with (
        _client() as client,
        client.websocket_connect("/api/v1/public/overlays/valid-token/ws") as websocket,
    ):
        assert websocket.receive_json()["type"] == "snapshot"
        websocket.send_text("x" * 5000)
        with pytest.raises(WebSocketDisconnect) as exc_info:
            websocket.receive_json()
        assert exc_info.value.code == 1009
