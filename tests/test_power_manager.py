from __future__ import annotations

import pytest

from backend.power_manager import PowerManager


@pytest.fixture
def manager() -> PowerManager:
    return PowerManager()


def test_battery_status_ranges(manager: PowerManager, monkeypatch: pytest.MonkeyPatch) -> None:
    def fake_read_float(file_path: str, divisor: float = 1.0) -> float | None:
        if file_path.endswith("capacity"):
            return 87.0
        if file_path.endswith("charge_full_design"):
            return 100.0
        if file_path.endswith("charge_full"):
            return 95.0
        return None

    def fake_read_text(file_path: str) -> str | None:
        if file_path.endswith("status"):
            return "Charging"
        return None

    monkeypatch.setattr(PowerManager, "_read_float_file", staticmethod(fake_read_float))
    monkeypatch.setattr(PowerManager, "_read_text_file", staticmethod(fake_read_text))

    battery = manager.get_battery_status()

    assert isinstance(battery["charging"], bool)
    assert isinstance(battery["percent"], float)
    assert isinstance(battery["health_percent"], float)
    assert 0.0 <= battery["percent"] <= 100.0
    assert 0.0 <= battery["health_percent"] <= 100.0
    assert battery["charging"] is True
    assert battery["percent"] == 87.0
    assert battery["health_percent"] == 95.0
