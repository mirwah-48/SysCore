from __future__ import annotations

from pydantic import BaseModel, Field


class FanInfo(BaseModel):
    index: int = 0
    name: str = ""
    current_speed: float = 0.0
    target_speed: float = 0.0
    auto_mode: bool = False


class FanStatusResponse(BaseModel):
    fan_count: int = 0
    fans: list[FanInfo] = Field(default_factory=list)
    service_status: str = "unknown"


class CPUStats(BaseModel):
    temp_celsius: float = 0.0
    load_percent: float = 0.0
    freq_mhz: float = 0.0
    power_watt: float = 0.0
    core_loads: list[float] = Field(default_factory=list)


class GPUStats(BaseModel):
    available: bool = False
    temp_celsius: float = 0.0
    load_percent: float = 0.0
    vram_used_gb: float = 0.0
    vram_total_gb: float = 0.0
    clock_mhz: float = 0.0
    power_watt: float = 0.0


class RAMStats(BaseModel):
    used_gb: float = 0.0
    total_gb: float = 0.0
    percent: float = 0.0


class StorageDevice(BaseModel):
    device: str = ""
    mountpoint: str = ""
    used_gb: float = 0.0
    total_gb: float = 0.0
    percent: float = 0.0
    read_mbps: float = 0.0
    write_mbps: float = 0.0


class NetworkStats(BaseModel):
    download_mbps: float = 0.0
    upload_mbps: float = 0.0


class SystemStatusResponse(BaseModel):
    cpu: CPUStats = Field(default_factory=CPUStats)
    gpu: GPUStats = Field(default_factory=GPUStats)
    ram: RAMStats = Field(default_factory=RAMStats)
    storage: list[StorageDevice] = Field(default_factory=list)
    network: NetworkStats = Field(default_factory=NetworkStats)
    device_model: str = ""
    timestamp: float = 0.0


class BatteryStatus(BaseModel):
    percent: float = 0.0
    charging: bool = False
    health_percent: float = 0.0


class AudioDevice(BaseModel):
    name: str = ""
    id: str = ""
    is_default: bool = False


class RGBSettings(BaseModel):
    available: bool = False
    color_supported: bool = False
    status_message: str = ""
    brightness: int = 0
    effect: str = "UNKNOWN"
    color_r: int = 0
    color_g: int = 0
    color_b: int = 0
    speed: int = 5


class SetFanSpeedRequest(BaseModel):
    speed: float = Field(default=50.0, ge=0.0, le=100.0)


class SetVolumeRequest(BaseModel):
    level: float = Field(default=50.0, ge=0.0, le=100.0)


class SetAudioProfileRequest(BaseModel):
    profile: str = "gaming"


class SetDefaultOutputRequest(BaseModel):
    device_id: str = Field(min_length=1)



class SetColorRequest(BaseModel):
    r: int = Field(default=255, ge=0, le=255)
    g: int = Field(default=255, ge=0, le=255)
    b: int = Field(default=255, ge=0, le=255)


class SetEffectRequest(BaseModel):
    effect: str = "static"
    speed: int = Field(default=5, ge=1, le=10)


class SetBrightnessRequest(BaseModel):
    level: int = Field(default=50, ge=0, le=100)


class SetZoneColorRequest(BaseModel):
    zone: int = Field(default=1, ge=1, le=4)
    r: int = Field(default=255, ge=0, le=255)
    g: int = Field(default=255, ge=0, le=255)
    b: int = Field(default=255, ge=0, le=255)