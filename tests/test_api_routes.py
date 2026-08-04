from __future__ import annotations

from fastapi.testclient import TestClient

from api import app
from api import routes as routes_module

client = TestClient(app)


def test_keyboard_zone_route_success(monkeypatch) -> None:
    captured: dict[str, int] = {}

    def fake_set_color_zone(zone: int, r: int, g: int, b: int) -> bool:
        captured.update({"zone": zone, "r": r, "g": g, "b": b})
        return True

    monkeypatch.setattr(routes_module.keyboard_rgb, "set_color_zone", fake_set_color_zone)

    response = client.post(
        "/api/keyboard/zone",
        json={"zone": 2, "r": 10, "g": 20, "b": 30},
    )

    assert response.status_code == 200
    assert response.json() == {"success": True}
    assert captured == {"zone": 2, "r": 10, "g": 20, "b": 30}


def test_keyboard_zone_route_unsupported(monkeypatch) -> None:
    monkeypatch.setattr(routes_module.keyboard_rgb, "set_color_zone", lambda *_args: False)

    response = client.post(
        "/api/keyboard/zone",
        json={"zone": 1, "r": 255, "g": 255, "b": 255},
    )

    assert response.status_code == 200
    assert response.json()["success"] is False
    assert "note" in response.json()


def test_set_audio_profile_invalid_returns_400() -> None:
    response = client.post("/api/audio/profile", json={"profile": "invalid-profile"})

    assert response.status_code == 400
    assert "Invalid audio profile" in response.json()["detail"]


def test_set_audio_profile_success(monkeypatch) -> None:
    monkeypatch.setattr(routes_module.audio_manager, "set_profile", lambda _profile: True)

    response = client.post("/api/audio/profile", json={"profile": "music"})

    assert response.status_code == 200
    assert response.json() == {"success": True, "profile": "music"}


def test_microphone_volume_routes(monkeypatch) -> None:
    monkeypatch.setattr(routes_module.audio_manager, "get_microphone_volume", lambda: 37.5)
    monkeypatch.setattr(routes_module.audio_manager, "set_microphone_volume", lambda _level: True)

    get_response = client.get("/api/audio/microphone-volume")
    set_response = client.post("/api/audio/microphone-volume", json={"level": 42.0})

    assert get_response.status_code == 200
    assert get_response.json() == {"level": 37.5}
    assert set_response.status_code == 200
    assert set_response.json() == {"success": True, "level": 42.0}


def test_set_default_output_route(monkeypatch) -> None:
    monkeypatch.setattr(routes_module.audio_manager, "set_default_output", lambda _device_id: True)

    response = client.post("/api/audio/default-output", json={"device_id": "55"})

    assert response.status_code == 200
    assert response.json() == {"success": True, "device_id": "55"}


def test_set_default_output_route_failure_returns_503(monkeypatch) -> None:
    monkeypatch.setattr(routes_module.audio_manager, "set_default_output", lambda _device_id: False)

    response = client.post("/api/audio/default-output", json={"device_id": "55"})

    assert response.status_code == 503
    assert "Failed to set default output" in response.json()["detail"]


def test_set_microphone_volume_failure_returns_503(monkeypatch) -> None:
    monkeypatch.setattr(routes_module.audio_manager, "set_microphone_volume", lambda _level: False)

    response = client.post("/api/audio/microphone-volume", json={"level": 42.0})

    assert response.status_code == 503
    assert "Failed to set microphone volume" in response.json()["detail"]


def test_keyboard_color_and_effect_return_unsupported_note(monkeypatch) -> None:
    monkeypatch.setattr(routes_module.keyboard_rgb, "set_color", lambda *_args: False)
    monkeypatch.setattr(routes_module.keyboard_rgb, "set_effect", lambda **_kwargs: False)

    color_response = client.post("/api/keyboard/color", json={"r": 1, "g": 2, "b": 3})
    effect_response = client.post("/api/keyboard/effect", json={"effect": "wave", "speed": 5})

    assert color_response.status_code == 200
    assert effect_response.status_code == 200
    assert color_response.json()["success"] is False
    assert effect_response.json()["success"] is False
    assert "note" in color_response.json()
    assert "note" in effect_response.json()
