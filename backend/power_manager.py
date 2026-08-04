from __future__ import annotations

import logging
import os

from backend.config import Config

logger = logging.getLogger(__name__)


class PowerManager:
	"""Power and battery status manager."""

	def __init__(self) -> None:
		self._battery_path = Config.BATTERY_PATH

	def get_battery_status(self) -> dict[str, float | bool]:
		"""Get real-time battery status from sysfs."""
		capacity = self._read_float_file(os.path.join(self._battery_path, "capacity"))
		status = self._read_text_file(os.path.join(self._battery_path, "status"))
		charge_full = self._read_float_file(os.path.join(self._battery_path, "charge_full"))
		charge_full_design = self._read_float_file(
			os.path.join(self._battery_path, "charge_full_design")
		)

		health_percent = 0.0
		if charge_full is not None and charge_full_design is not None and charge_full_design > 0:
			health_percent = (charge_full / charge_full_design) * 100.0

		charging = False
		if status is not None:
			charging = status.strip().lower() == "charging"

		return {
			"percent": float(capacity) if capacity is not None else 0.0,
			"charging": charging,
			"health_percent": float(health_percent),
		}

	@staticmethod
	def _read_text_file(file_path: str) -> str | None:
		if not os.path.exists(file_path):
			return None

		try:
			with open(file_path, "r", encoding="utf-8") as file:
				return file.read().strip()
		except (PermissionError, FileNotFoundError, OSError) as exc:
			logger.warning("Cannot read '%s': %s", file_path, exc)
			return None

	@staticmethod
	def _read_float_file(file_path: str, divisor: float = 1.0) -> float | None:
		value = PowerManager._read_text_file(file_path)
		if value is None:
			return None

		try:
			return float(value) / divisor
		except ValueError:
			logger.warning("Cannot parse numeric value from '%s': %r", file_path, value)
			return None
