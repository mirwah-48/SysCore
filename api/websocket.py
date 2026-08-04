from __future__ import annotations

import asyncio
import logging
import time

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from api.routes import hardware_monitor, nbfc_client
from api.schemas import CPUStats, FanInfo, GPUStats, RAMStats
from backend.config import Config
from backend.nbfc_client import NBFCConnectionError

logger = logging.getLogger(__name__)

router = APIRouter()


def _safe_cpu_stats() -> CPUStats:
	try:
		return CPUStats(**hardware_monitor.get_cpu_stats())
	except Exception as exc:
		logger.warning("Failed to collect CPU stats for websocket: %s", exc)
		return CPUStats()


def _safe_gpu_stats() -> GPUStats:
	try:
		return GPUStats(**hardware_monitor.get_gpu_stats())
	except Exception as exc:
		logger.warning("Failed to collect GPU stats for websocket: %s", exc)
		return GPUStats()


def _safe_ram_stats() -> RAMStats:
	try:
		return RAMStats(**hardware_monitor.get_ram_stats())
	except Exception as exc:
		logger.warning("Failed to collect RAM stats for websocket: %s", exc)
		return RAMStats()


def _safe_fan_stats() -> list[FanInfo]:
	try:
		status = nbfc_client.get_status()
		raw_fans = status.get("fans", [])
		return [FanInfo(**fan) for fan in raw_fans]
	except NBFCConnectionError:
		return []
	except Exception as exc:
		logger.warning("Failed to collect fan stats for websocket: %s", exc)
		return []


@router.websocket("/ws/metrics")
async def ws_metrics(websocket: WebSocket) -> None:
	await websocket.accept()

	try:
		while True:
			cpu = _safe_cpu_stats()
			gpu = _safe_gpu_stats()
			ram = _safe_ram_stats()
			fans = _safe_fan_stats()

			payload = {
				"type": "metrics",
				"cpu": cpu.model_dump(),
				"gpu": gpu.model_dump(),
				"ram": ram.model_dump(),
				"fans": [fan.model_dump() for fan in fans],
				"timestamp": float(time.time()),
			}

			await websocket.send_json(payload)
			await asyncio.sleep(Config.POLL_INTERVAL_SEC)
	except WebSocketDisconnect:
		return
	except Exception as exc:
		logger.warning("Metrics websocket loop stopped due to error: %s", exc)
		try:
			await websocket.close(code=1011)
		except Exception:
			pass


@router.websocket("/ws/alerts")
async def ws_alerts(websocket: WebSocket) -> None:
	await websocket.accept()

	cpu_warning_active = False
	cpu_critical_active = False
	gpu_warning_active = False
	gpu_critical_active = False

	try:
		while True:
			cpu = _safe_cpu_stats()
			gpu = _safe_gpu_stats()

			cpu_temp = float(cpu.temp_celsius)
			gpu_temp = float(gpu.temp_celsius)

			if cpu_temp > 95.0:
				if not cpu_critical_active:
					await websocket.send_json(
						{
							"type": "alert",
							"level": "critical",
							"source": "cpu",
							"message": f"CPU temperature critical: {cpu_temp:.1f}C (>95C)",
						}
					)
				cpu_critical_active = True
				cpu_warning_active = True
			elif cpu_temp > 90.0:
				if not cpu_warning_active:
					await websocket.send_json(
						{
							"type": "alert",
							"level": "warning",
							"source": "cpu",
							"message": f"CPU temperature high: {cpu_temp:.1f}C (>90C)",
						}
					)
				cpu_warning_active = True
				cpu_critical_active = False
			else:
				cpu_warning_active = False
				cpu_critical_active = False

			if gpu_temp > 93.0:
				if not gpu_critical_active:
					await websocket.send_json(
						{
							"type": "alert",
							"level": "critical",
							"source": "gpu",
							"message": f"GPU temperature critical: {gpu_temp:.1f}C (>93C)",
						}
					)
				gpu_critical_active = True
				gpu_warning_active = True
			elif gpu_temp > 88.0:
				if not gpu_warning_active:
					await websocket.send_json(
						{
							"type": "alert",
							"level": "warning",
							"source": "gpu",
							"message": f"GPU temperature high: {gpu_temp:.1f}C (>88C)",
						}
					)
				gpu_warning_active = True
				gpu_critical_active = False
			else:
				gpu_warning_active = False
				gpu_critical_active = False

			await asyncio.sleep(Config.POLL_INTERVAL_SEC)
	except WebSocketDisconnect:
		return
	except Exception as exc:
		logger.warning("Alerts websocket loop stopped due to error: %s", exc)
		try:
			await websocket.close(code=1011)
		except Exception:
			pass
