from __future__ import annotations

import logging
import re
import subprocess
from enum import Enum
from typing import Any

logger = logging.getLogger(__name__)


class AudioProfile(str, Enum):
	GAMING = "gaming"
	MUSIC = "music"
	MOVIE = "movie"
	COMMUNICATION = "communication"


AUDIO_PROFILE_PRESETS: dict[AudioProfile, dict[str, float]] = {
	AudioProfile.GAMING: {
		"bass_boost": 72.0,
		"treble": 58.0,
		"surround_level": 78.0,
	},
	AudioProfile.MUSIC: {
		"bass_boost": 64.0,
		"treble": 66.0,
		"surround_level": 42.0,
	},
	AudioProfile.MOVIE: {
		"bass_boost": 68.0,
		"treble": 60.0,
		"surround_level": 74.0,
	},
	AudioProfile.COMMUNICATION: {
		"bass_boost": 40.0,
		"treble": 70.0,
		"surround_level": 18.0,
	},
}


class AudioManager:
	def __init__(self) -> None:
		self._audio_system = self._detect_audio_system()
		self._active_profile = AudioProfile.GAMING
		self._active_preset = dict(AUDIO_PROFILE_PRESETS[self._active_profile])

	def _detect_audio_system(self) -> str:
		wpctl_check = self._run_command(["which", "wpctl"])
		if wpctl_check and wpctl_check.returncode == 0 and wpctl_check.stdout.strip():
			return "pipewire"

		pactl_check = self._run_command(["which", "pactl"])
		if pactl_check and pactl_check.returncode == 0 and pactl_check.stdout.strip():
			return "pulseaudio"

		return "none"

	def get_active_profile(self) -> AudioProfile:
		return self._active_profile

	def set_profile(self, profile: AudioProfile) -> bool:
		if not isinstance(profile, AudioProfile):
			logger.warning("Ignoring invalid audio profile: %r", profile)
			return False

		self._active_profile = profile
		self._active_preset = dict(AUDIO_PROFILE_PRESETS[profile])
		return True

	def get_volume(self) -> float:
		if self._audio_system == "pipewire":
			result = self._run_command(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"])
			if not result or result.returncode != 0:
				return 0.0
			return self._parse_wpctl_volume(result.stdout)

		if self._audio_system == "pulseaudio":
			result = self._run_command(["pactl", "get-sink-volume", "@DEFAULT_SINK@"])
			if not result or result.returncode != 0:
				return 0.0
			return self._parse_percent_from_text(result.stdout)

		return 0.0

	def set_volume(self, level: float) -> bool:
		if level < 0.0 or level > 100.0:
			logger.warning("Volume out of range: %s", level)
			return False

		if self._audio_system == "pipewire":
			normalized = level / 100.0
			result = self._run_command(
				["wpctl", "set-volume", "@DEFAULT_AUDIO_SINK@", f"{normalized:.2f}"]
			)
			return bool(result and result.returncode == 0)

		if self._audio_system == "pulseaudio":
			result = self._run_command(
				["pactl", "set-sink-volume", "@DEFAULT_SINK@", f"{level:.0f}%"]
			)
			return bool(result and result.returncode == 0)

		return False

	def get_microphone_volume(self) -> float:
		if self._audio_system == "pipewire":
			result = self._run_command(["wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@"])
			if not result or result.returncode != 0:
				return 0.0
			return self._parse_wpctl_volume(result.stdout)

		if self._audio_system == "pulseaudio":
			result = self._run_command(["pactl", "get-source-volume", "@DEFAULT_SOURCE@"])
			if not result or result.returncode != 0:
				return 0.0
			return self._parse_percent_from_text(result.stdout)

		return 0.0

	def set_microphone_volume(self, level: float) -> bool:
		if level < 0.0 or level > 100.0:
			logger.warning("Microphone volume out of range: %s", level)
			return False

		if self._audio_system == "pipewire":
			normalized = level / 100.0
			result = self._run_command(
				["wpctl", "set-volume", "@DEFAULT_AUDIO_SOURCE@", f"{normalized:.2f}"]
			)
			return bool(result and result.returncode == 0)

		if self._audio_system == "pulseaudio":
			result = self._run_command(
				["pactl", "set-source-volume", "@DEFAULT_SOURCE@", f"{level:.0f}%"]
			)
			return bool(result and result.returncode == 0)

		return False

	def set_mute(self, muted: bool) -> bool:
		if self._audio_system == "pipewire":
			current_mute = self._get_wpctl_sink_mute_state()
			if current_mute is not None and current_mute == muted:
				return True

			result = self._run_command(
				["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"]
			)
			return bool(result and result.returncode == 0)

		if self._audio_system == "pulseaudio":
			current_mute = self._get_pactl_sink_mute_state()
			if current_mute is not None and current_mute == muted:
				return True

			result = self._run_command(["pactl", "set-sink-mute", "@DEFAULT_SINK@", "toggle"])
			return bool(result and result.returncode == 0)

		return False

	def list_output_devices(self) -> list[dict[str, Any]]:
		if self._audio_system == "pipewire":
			result = self._run_command(["wpctl", "status"])
			if not result or result.returncode != 0:
				return []
			return self._parse_wpctl_sinks(result.stdout)

		if self._audio_system == "pulseaudio":
			return self._list_pactl_output_devices()

		return []

	def set_default_output(self, device_id: str) -> bool:
		if not device_id:
			logger.warning("Device id cannot be empty.")
			return False

		if self._audio_system == "pipewire":
			result = self._run_command(["wpctl", "set-default", device_id])
			return bool(result and result.returncode == 0)

		if self._audio_system == "pulseaudio":
			result = self._run_command(["pactl", "set-default-sink", device_id])
			return bool(result and result.returncode == 0)

		return False

	@staticmethod
	def _run_command(command: list[str]) -> subprocess.CompletedProcess[str] | None:
		try:
			return subprocess.run(command, capture_output=True, timeout=3, text=True)
		except (FileNotFoundError, PermissionError, OSError, subprocess.TimeoutExpired) as exc:
			logger.warning("Audio command failed (%s): %s", " ".join(command), exc)
			return None

	@staticmethod
	def _parse_wpctl_volume(output: str) -> float:
		match = re.search(r"Volume:\s*([0-9]*\.?[0-9]+)", output)
		if not match:
			logger.warning("Failed to parse wpctl volume output: %r", output)
			return 0.0

		return float(match.group(1)) * 100.0

	@staticmethod
	def _parse_percent_from_text(output: str) -> float:
		match = re.search(r"([0-9]+)%", output)
		if not match:
			logger.warning("Failed to parse percentage output: %r", output)
			return 0.0

		return float(match.group(1))

	def _get_wpctl_sink_mute_state(self) -> bool | None:
		result = self._run_command(["wpctl", "get-volume", "@DEFAULT_AUDIO_SINK@"])
		if not result or result.returncode != 0:
			return None
		return "[MUTED]" in result.stdout

	def _get_pactl_sink_mute_state(self) -> bool | None:
		result = self._run_command(["pactl", "get-sink-mute", "@DEFAULT_SINK@"])
		if not result or result.returncode != 0:
			return None

		lowered = result.stdout.lower()
		if "yes" in lowered:
			return True
		if "no" in lowered:
			return False
		return None

	def _parse_wpctl_sinks(self, output: str) -> list[dict[str, Any]]:
		devices: list[dict[str, Any]] = []
		in_sinks_section = False

		for line in output.splitlines():
			if "Sinks:" in line and "Audio" not in line:
				in_sinks_section = True
				continue

			if in_sinks_section and "Sink endpoints:" in line:
				break

			if not in_sinks_section:
				continue

			cleaned = re.sub(r"^[^0-9*]+", "", line).strip()
			if not cleaned:
				continue

			is_default = cleaned.startswith("*")
			if is_default:
				cleaned = cleaned[1:].strip()

			match = re.match(r"([0-9]+)\.\s+(.+?)(?:\s+\[.*\])?$", cleaned)
			if not match:
				continue

			devices.append(
				{
					"name": match.group(2).strip(),
					"id": match.group(1),
					"is_default": is_default,
				}
			)

		return devices

	def _list_pactl_output_devices(self) -> list[dict[str, Any]]:
		result = self._run_command(["pactl", "list", "short", "sinks"])
		if not result or result.returncode != 0:
			return []

		default_sink = ""
		default_result = self._run_command(["pactl", "get-default-sink"])
		if default_result and default_result.returncode == 0:
			default_sink = default_result.stdout.strip()

		devices: list[dict[str, Any]] = []
		for line in result.stdout.splitlines():
			columns = line.split("\t")
			if len(columns) < 2:
				continue

			sink_id = columns[0].strip()
			sink_name = columns[1].strip()
			devices.append(
				{
					"name": sink_name,
					"id": sink_id,
					"is_default": sink_name == default_sink,
				}
			)

		return devices
