from __future__ import annotations

import os
import time
from typing import Any

import psutil

from backend.config import Config


class HardwareMonitor:
    def __init__(self) -> None:
        self._cpu_temp_source = Config.CPU_TEMP_SOURCE
        self._last_net_counters = None
        self._last_net_timestamp = None

    @staticmethod
    def get_device_model() -> str:
        vendor = ""
        product = ""
        try:
            if os.path.exists("/sys/class/dmi/id/sys_vendor"):
                with open("/sys/class/dmi/id/sys_vendor", "r", encoding="utf-8") as source:
                    vendor = source.read().strip()
            if os.path.exists("/sys/class/dmi/id/product_name"):
                with open("/sys/class/dmi/id/product_name", "r", encoding="utf-8") as source:
                    product = source.read().strip()
        except Exception:
            pass

        if vendor and product:
            return f"{vendor} {product}"
        return product or vendor or "Linux Device"

    @staticmethod
    def _bytes_to_gb(value: float | int) -> float:
        return float(value) / (1024.0 ** 3)

    def _read_cpu_temp_from_sys(self) -> float:
        try:
            with open(self._cpu_temp_source, "r", encoding="utf-8") as source:
                raw = source.read().strip()
            return float(raw) / 1000.0
        except (PermissionError, FileNotFoundError, OSError, ValueError):
            return 0.0

    def get_cpu_stats(self) -> dict[str, Any]:
        temp_celsius = 0.0
        try:
            temp_sources = psutil.sensors_temperatures() or {}
        except Exception:
            temp_sources = {}

        coretemp_readings = temp_sources.get("coretemp") or []
        if coretemp_readings:
            # Prefer 'Package id 0' sensor — represents overall CPU package temp,
            # which matches what system monitors (e.g. GNOME, KDE) display.
            package_reading = next(
                (
                    r for r in coretemp_readings
                    if "package" in getattr(r, "label", "").lower()
                ),
                None,
            )
            # Fall back to first available core reading if no package sensor.
            chosen = package_reading or coretemp_readings[0]
            current_temp = getattr(chosen, "current", None)
            if isinstance(current_temp, (int, float)):
                temp_celsius = float(current_temp)

        if temp_celsius == 0.0:
            temp_celsius = self._read_cpu_temp_from_sys()

        freq = psutil.cpu_freq()

        return {
            "temp_celsius": temp_celsius,
            "load_percent": float(psutil.cpu_percent(interval=0.1)),
            "freq_mhz": float(freq.current) if freq else 0.0,
            "power_watt": 0.0,
            "core_loads": [float(value) for value in psutil.cpu_percent(percpu=True)],
        }

    def get_gpu_stats(self) -> dict[str, float | bool]:
        fallback = {
            "available": False,
            "temp_celsius": 0.0,
            "load_percent": 0.0,
            "vram_used_gb": 0.0,
            "vram_total_gb": 0.0,
            "clock_mhz": 0.0,
            "power_watt": 0.0,
        }

        try:
            from py3nvml.py3nvml import (  # type: ignore
                NVML_CLOCK_GRAPHICS,
                NVML_TEMPERATURE_GPU,
                nvmlDeviceGetClockInfo,
                nvmlDeviceGetHandleByIndex,
                nvmlDeviceGetMemoryInfo,
                nvmlDeviceGetPowerUsage,
                nvmlDeviceGetTemperature,
                nvmlDeviceGetUtilizationRates,
                nvmlInit,
                nvmlShutdown,
            )
        except Exception:
            return fallback

        initialized = False
        try:
            nvmlInit()
            initialized = True

            handle = nvmlDeviceGetHandleByIndex(0)
            utilization = nvmlDeviceGetUtilizationRates(handle)
            memory = nvmlDeviceGetMemoryInfo(handle)

            return {
                "available": True,
                "temp_celsius": float(nvmlDeviceGetTemperature(handle, NVML_TEMPERATURE_GPU)),
                "load_percent": float(utilization.gpu),
                "vram_used_gb": self._bytes_to_gb(memory.used),
                "vram_total_gb": self._bytes_to_gb(memory.total),
                "clock_mhz": float(nvmlDeviceGetClockInfo(handle, NVML_CLOCK_GRAPHICS)),
                "power_watt": float(nvmlDeviceGetPowerUsage(handle)) / 1000.0,
            }
        except Exception:
            return fallback
        finally:
            if initialized:
                try:
                    nvmlShutdown()
                except Exception:
                    pass

    def get_ram_stats(self) -> dict[str, float]:
        memory = psutil.virtual_memory()
        return {
            "used_gb": self._bytes_to_gb(memory.used),
            "total_gb": self._bytes_to_gb(memory.total),
            "percent": float(memory.percent),
        }

    def get_storage_stats(self) -> list[dict[str, float | str]]:
        storage_stats: list[dict[str, float | str]] = []

        for partition in psutil.disk_partitions(all=False):
            try:
                usage = psutil.disk_usage(partition.mountpoint)
            except (PermissionError, FileNotFoundError, OSError):
                continue

            storage_stats.append(
                {
                    "device": partition.device,
                    "mountpoint": partition.mountpoint,
                    "used_gb": self._bytes_to_gb(usage.used),
                    "total_gb": self._bytes_to_gb(usage.total),
                    "percent": float(usage.percent),
                    "read_mbps": 0.0,
                    "write_mbps": 0.0,
                }
            )

        return storage_stats

    def get_network_stats(self) -> dict[str, float]:
        now = time.monotonic()
        counters = psutil.net_io_counters()
        if counters is None:
            return {"download_mbps": 0.0, "upload_mbps": 0.0}

        if self._last_net_counters is None or self._last_net_timestamp is None:
            self._last_net_counters = counters
            self._last_net_timestamp = now
            return {"download_mbps": 0.0, "upload_mbps": 0.0}

        elapsed = now - self._last_net_timestamp
        if elapsed <= 0:
            self._last_net_counters = counters
            self._last_net_timestamp = now
            return {"download_mbps": 0.0, "upload_mbps": 0.0}

        downloaded_bytes = counters.bytes_recv - self._last_net_counters.bytes_recv
        uploaded_bytes = counters.bytes_sent - self._last_net_counters.bytes_sent

        self._last_net_counters = counters
        self._last_net_timestamp = now

        download_mbps = max(0.0, (float(downloaded_bytes) * 8.0) / (elapsed * 1_000_000.0))
        upload_mbps = max(0.0, (float(uploaded_bytes) * 8.0) / (elapsed * 1_000_000.0))

        return {
            "download_mbps": download_mbps,
            "upload_mbps": upload_mbps,
        }