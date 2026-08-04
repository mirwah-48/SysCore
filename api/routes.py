from __future__ import annotations

import time
from typing import Annotated, Any

from fastapi import APIRouter, HTTPException, Path, Query

from api.schemas import (
	AudioDevice,
	BatteryStatus,
	CPUStats,
	FanStatusResponse,
	GPUStats,
	NetworkStats,
	RAMStats,
	RGBSettings,
	SetAudioProfileRequest,
	SetBrightnessRequest,
	SetColorRequest,
	SetDefaultOutputRequest,
	SetEffectRequest,
	SetFanSpeedRequest,
	SetZoneColorRequest,
	SetVolumeRequest,
	StorageDevice,
	SystemStatusResponse,
)
from backend.audio_manager import AudioManager
from backend.audio_manager import AudioProfile
from backend.hardware_monitor import HardwareMonitor
from backend.keyboard_rgb import KeyboardRGB, RGBEffect
from backend.nbfc_client import NBFCClient, NBFCConnectionError
from backend.power_manager import PowerManager

router = APIRouter()

nbfc_client = NBFCClient()
hardware_monitor = HardwareMonitor()
power_manager = PowerManager()
audio_manager = AudioManager()
keyboard_rgb = KeyboardRGB()

RGB_UNSUPPORTED_NOTE = "RGB color not supported on this device"


def _keyboard_result(success: bool) -> dict[str, Any]:
	if success:
		return {"success": True}
	return {"success": False, "note": RGB_UNSUPPORTED_NOTE}


@router.get("/api/status", response_model=SystemStatusResponse)
def get_system_status() -> SystemStatusResponse:
	try:
		cpu_data = CPUStats(**hardware_monitor.get_cpu_stats())
		gpu_data = GPUStats(**hardware_monitor.get_gpu_stats())
		ram_data = RAMStats(**hardware_monitor.get_ram_stats())
		storage_data = [StorageDevice(**item) for item in hardware_monitor.get_storage_stats()]
		network_data = NetworkStats(**hardware_monitor.get_network_stats())
		device_model = hardware_monitor.get_device_model()

		return SystemStatusResponse(
			cpu=cpu_data,
			gpu=gpu_data,
			ram=ram_data,
			storage=storage_data,
			network=network_data,
			device_model=device_model,
			timestamp=float(time.time()),
		)
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to get system status: {exc}") from exc


@router.get("/api/fans", response_model=FanStatusResponse)
def get_fan_status() -> FanStatusResponse:
	try:
		status = nbfc_client.get_status()
		return FanStatusResponse(**status)
	except NBFCConnectionError as exc:
		raise HTTPException(
			status_code=503,
			detail=f"NBFC service unavailable: {exc}",
		) from exc
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to get fan status: {exc}") from exc


@router.post("/api/fans/{index}/speed")
def set_fan_speed(
	index: Annotated[int, Path(ge=0)],
	request: SetFanSpeedRequest,
) -> dict[str, Any]:
	try:
		success = nbfc_client.set_fan_speed(index, request.speed)
		return {
			"success": success,
			"message": "Fan speed updated" if success else "Failed to update fan speed",
		}
	except NBFCConnectionError as exc:
		raise HTTPException(
			status_code=503,
			detail=f"NBFC service unavailable: {exc}",
		) from exc
	except ValueError as exc:
		raise HTTPException(status_code=400, detail=str(exc)) from exc
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to set fan speed: {exc}") from exc


@router.post("/api/fans/{index}/auto")
def set_fan_auto(index: Annotated[int, Path(ge=0)]) -> dict[str, bool]:
	try:
		success = nbfc_client.set_fan_auto(index)
		return {"success": success}
	except NBFCConnectionError as exc:
		raise HTTPException(
			status_code=503,
			detail=f"NBFC service unavailable: {exc}",
		) from exc
	except ValueError as exc:
		raise HTTPException(status_code=400, detail=str(exc)) from exc
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to set fan auto mode: {exc}") from exc


@router.get("/api/power/battery", response_model=BatteryStatus)
def get_battery_status() -> BatteryStatus:
	try:
		return BatteryStatus(**power_manager.get_battery_status())
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to get battery status: {exc}") from exc


@router.get("/api/audio/volume")
def get_audio_volume() -> dict[str, float]:
	try:
		level = float(audio_manager.get_volume())
		return {"level": level}
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to get audio volume: {exc}") from exc


@router.post("/api/audio/volume")
def set_audio_volume(request: SetVolumeRequest) -> dict[str, Any]:
	try:
		success = audio_manager.set_volume(request.level)
		if not success:
			raise HTTPException(status_code=503, detail="Failed to set audio volume")
		return {"success": success, "level": float(request.level)}
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to set audio volume: {exc}") from exc


@router.get("/api/audio/microphone-volume")
def get_microphone_volume() -> dict[str, float]:
	try:
		level = float(audio_manager.get_microphone_volume())
		return {"level": level}
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to get microphone volume: {exc}") from exc


@router.post("/api/audio/microphone-volume")
def set_microphone_volume(request: SetVolumeRequest) -> dict[str, Any]:
	try:
		success = audio_manager.set_microphone_volume(request.level)
		if not success:
			raise HTTPException(status_code=503, detail="Failed to set microphone volume")
		return {"success": success, "level": float(request.level)}
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to set microphone volume: {exc}") from exc


@router.get("/api/audio/profile")
def get_audio_profile() -> dict[str, str]:
	try:
		return {"profile": audio_manager.get_active_profile().value}
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to get audio profile: {exc}") from exc


@router.post("/api/audio/profile")
def set_audio_profile(request: SetAudioProfileRequest) -> dict[str, Any]:
	try:
		try:
			profile = AudioProfile(request.profile.strip().lower())
		except ValueError as exc:
			raise HTTPException(status_code=400, detail=f"Invalid audio profile: {request.profile}") from exc

		success = audio_manager.set_profile(profile)
		return {"success": success, "profile": profile.value}
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to set audio profile: {exc}") from exc


@router.get("/api/audio/devices", response_model=list[AudioDevice])
def list_audio_devices() -> list[AudioDevice]:
	try:
		devices = audio_manager.list_output_devices()
		return [AudioDevice(**item) for item in devices]
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to list audio devices: {exc}") from exc


@router.post("/api/audio/default-output")
def set_default_audio_output(request: SetDefaultOutputRequest) -> dict[str, Any]:
	try:
		success = audio_manager.set_default_output(request.device_id)
		if not success:
			raise HTTPException(status_code=503, detail="Failed to set default output device")
		return {"success": success, "device_id": request.device_id}
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to set default output device: {exc}") from exc


@router.post("/api/audio/mute")
def set_audio_mute(muted: Annotated[bool, Query(...)]) -> dict[str, bool]:
	try:
		success = audio_manager.set_mute(muted)
		if not success:
			raise HTTPException(status_code=503, detail="Failed to update mute state")
		return {"success": success, "muted": muted}
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to update mute state: {exc}") from exc


@router.get("/api/keyboard/settings", response_model=RGBSettings)
def get_keyboard_settings() -> RGBSettings:
	try:
		return RGBSettings(**keyboard_rgb.get_current_settings())
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to get keyboard settings: {exc}") from exc


@router.post("/api/keyboard/brightness")
def set_keyboard_brightness(request: SetBrightnessRequest) -> dict[str, bool]:
	try:
		success = keyboard_rgb.set_brightness(request.level)
		return {"success": success}
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to set keyboard brightness: {exc}") from exc


@router.post("/api/keyboard/color")
def set_keyboard_color(request: SetColorRequest) -> dict[str, Any]:
	try:
		success = keyboard_rgb.set_color(request.r, request.g, request.b)
		return _keyboard_result(success)
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to set keyboard color: {exc}") from exc


@router.post("/api/keyboard/effect")
def set_keyboard_effect(request: SetEffectRequest) -> dict[str, Any]:
	try:
		effect_value = request.effect.strip().lower()
		try:
			effect = RGBEffect(effect_value)
		except ValueError:
			effect = RGBEffect.STATIC

		success = keyboard_rgb.set_effect(effect=effect, speed=request.speed)
		return _keyboard_result(success)
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to set keyboard effect: {exc}") from exc


@router.post("/api/keyboard/zone")
def set_keyboard_zone_color(request: SetZoneColorRequest) -> dict[str, Any]:
	try:
		success = keyboard_rgb.set_color_zone(request.zone, request.r, request.g, request.b)
		return _keyboard_result(success)
	except HTTPException:
		raise
	except Exception as exc:
		raise HTTPException(status_code=500, detail=f"Failed to set keyboard zone color: {exc}") from exc
