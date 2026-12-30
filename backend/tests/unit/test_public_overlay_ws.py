from uuid import uuid7

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from adapters.api.dependencies import get_overlay_service
from adapters.api.routes.public import router as public_router
from domain.entities import Animation, Character, Overlay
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
            token=token,
        )
        animation = Animation(
            id=uuid7(),
            character_id=character.id,
            name="Wave",
            file_url="https://cdn.example/wave.glb",
        )
        return overlay, character, [animation]


def _client() -> TestClient:
    app = FastAPI()
    app.include_router(public_router, prefix="/api/v1")
    app.dependency_overrides[get_overlay_service] = lambda: FakeOverlayService()
    return TestClient(app)


def test_public_overlay_websocket_snapshot_and_ping() -> None:
    with _client() as client:
        with client.websocket_connect(
            "/api/v1/public/overlays/valid-token/ws"
        ) as websocket:
            snapshot = websocket.receive_json()
            assert snapshot["type"] == "snapshot"
            assert snapshot["overlay"]["character"]["name"] == "Hero"
            assert len(snapshot["overlay"]["animations"]) == 1
            websocket.send_text("ping")
            assert websocket.receive_json() == {"type": "pong"}


def test_public_overlay_websocket_rejects_unknown_token() -> None:
    with _client() as client:
        with pytest.raises(WebSocketDisconnect) as exc_info:
            with client.websocket_connect(
                "/api/v1/public/overlays/bad-token/ws"
            ) as websocket:
                websocket.receive_json()
        assert exc_info.value.code == 1008
