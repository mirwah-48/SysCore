from __future__ import annotations

import builtins
import sys
from types import ModuleType, SimpleNamespace
from unittest.mock import patch

import pytest

from backend.hardware_monitor import HardwareMonitor


def test_cpu_stats_schema(monkeypatch: pytest.MonkeyPatch) -> None:
    monitor = HardwareMonitor()

    monkeypatch.setattr(
        "backend.hardware_monitor.psutil.sensors_temperatures",
        lambda: {"coretemp": [SimpleNamespace(current=46.0)]},
    )

    def fake_cpu_percent(interval: float | None = None, percpu: bool = False):
        if percpu:
            return [45.0, 62.0, 30.0, 80.0]
        return 62.0

    monkeypatch.setattr("backend.hardware_monitor.psutil.cpu_percent", fake_cpu_percent)
    monkeypatch.setattr(
        "backend.hardware_monitor.psutil.cpu_freq",
        lambda: SimpleNamespace(current=4800.0),
    )

    stats = monitor.get_cpu_stats()

    expected_keys = {"temp_celsius", "load_percent", "freq_mhz", "power_watt", "core_loads"}
    assert expected_keys.issubset(stats.keys())
    assert isinstance(stats["temp_celsius"], float)
    assert isinstance(stats["load_percent"], float)
    assert isinstance(stats["freq_mhz"], float)
    assert isinstance(stats["power_watt"], float)
    assert isinstance(stats["core_loads"], list)
    assert all(isinstance(core_value, float) for core_value in stats["core_loads"])


def test_gpu_stats_nvidia_available() -> None:
    monitor = HardwareMonitor()

    fake_package = ModuleType("py3nvml")
    fake_package.__path__ = []  # type: ignore[attr-defined]
    fake_module = ModuleType("py3nvml.py3nvml")
    setattr(fake_package, "py3nvml", fake_module)

    setattr(fake_module, "NVML_CLOCK_GRAPHICS", 0)
    setattr(fake_module, "NVML_TEMPERATURE_GPU", 0)

    setattr(fake_module, "nvmlInit", lambda: None)
    setattr(fake_module, "nvmlShutdown", lambda: None)
    setattr(fake_module, "nvmlDeviceGetHandleByIndex", lambda _index: object())
    setattr(fake_module, "nvmlDeviceGetTemperature", lambda _handle, _sensor: 84.0)
    setattr(fake_module, "nvmlDeviceGetClockInfo", lambda _handle, _clock_type: 1870.0)
    setattr(fake_module, "nvmlDeviceGetPowerUsage", lambda _handle: 95_000)
    setattr(fake_module, "nvmlDeviceGetUtilizationRates", lambda _handle: SimpleNamespace(gpu=71.0))
    setattr(
        fake_module,
        "nvmlDeviceGetMemoryInfo",
        lambda _handle: SimpleNamespace(total=8 * 1024**3, used=int(6.2 * 1024**3)),
    )

    with patch.dict(sys.modules, {"py3nvml": fake_package, "py3nvml.py3nvml": fake_module}):
        stats = monitor.get_gpu_stats()

    assert stats["available"] is True
    assert stats["temp_celsius"] == pytest.approx(84.0)
    assert stats["load_percent"] == pytest.approx(71.0)
    assert stats["vram_used_gb"] == pytest.approx(6.2, rel=1e-3)
    assert stats["vram_total_gb"] == pytest.approx(8.0, rel=1e-3)
    assert stats["clock_mhz"] == pytest.approx(1870.0)
    assert stats["power_watt"] == pytest.approx(95.0)


def test_gpu_stats_nvidia_unavailable() -> None:
    monitor = HardwareMonitor()

    real_import = builtins.__import__

    def fake_import(name, globals=None, locals=None, fromlist=(), level=0):
        if name == "py3nvml.py3nvml":
            raise ImportError("py3nvml not installed")
        return real_import(name, globals, locals, fromlist, level)

    with patch("builtins.__import__", side_effect=fake_import):
        stats = monitor.get_gpu_stats()

    assert stats["available"] is False
    assert stats["temp_celsius"] == 0.0
    assert stats["load_percent"] == 0.0
    assert stats["vram_used_gb"] == 0.0
    assert stats["vram_total_gb"] == 0.0
    assert stats["clock_mhz"] == 0.0
    assert stats["power_watt"] == 0.0


def test_ram_percent_range(monkeypatch: pytest.MonkeyPatch) -> None:
    monitor = HardwareMonitor()

    monkeypatch.setattr(
        "backend.hardware_monitor.psutil.virtual_memory",
        lambda: SimpleNamespace(used=18 * 1024**3, total=32 * 1024**3, percent=57.5),
    )

    stats = monitor.get_ram_stats()

    assert isinstance(stats["percent"], float)
    assert 0.0 <= stats["percent"] <= 100.0


def test_storage_returns_list(monkeypatch: pytest.MonkeyPatch) -> None:
    monitor = HardwareMonitor()

    monkeypatch.setattr(
        "backend.hardware_monitor.psutil.disk_partitions",
        lambda all=False: [SimpleNamespace(device="/dev/nvme0n1", mountpoint="/")],
    )
    monkeypatch.setattr(
        "backend.hardware_monitor.psutil.disk_usage",
        lambda _mountpoint: SimpleNamespace(
            used=int(342 * 1024**3),
            total=int(1000 * 1024**3),
            percent=34.2,
        ),
    )

    stats = monitor.get_storage_stats()

    assert isinstance(stats, list)
    assert len(stats) >= 1

    required_keys = {"device", "mountpoint", "used_gb", "total_gb", "percent"}
    for item in stats:
        assert required_keys.issubset(item.keys())


def test_network_non_negative(monkeypatch: pytest.MonkeyPatch) -> None:
    monitor = HardwareMonitor()

    counters_iter = iter(
        [
            SimpleNamespace(bytes_recv=1_000, bytes_sent=500),
            SimpleNamespace(bytes_recv=4_000, bytes_sent=2_000),
        ]
    )
    time_iter = iter([100.0, 101.0])

    monkeypatch.setattr(
        "backend.hardware_monitor.psutil.net_io_counters",
        lambda: next(counters_iter),
    )
    monkeypatch.setattr("backend.hardware_monitor.time.monotonic", lambda: next(time_iter))

    _ = monitor.get_network_stats()
    stats = monitor.get_network_stats()

    assert stats["download_mbps"] >= 0.0
    assert stats["upload_mbps"] >= 0.0
