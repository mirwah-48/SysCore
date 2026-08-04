from __future__ import annotations

import logging
import os
from enum import Enum
from typing import Any

from backend.config import Config

logger = logging.getLogger(__name__)

_MODE_MAP = {
    "static": 0,
    "breathing": 1,
    "rainbow": 2,
    "wave": 3,
    "ripple": 4,
    "reactive": 5,
    "off": 0,
}


class RGBEffect(str, Enum):
    STATIC = "static"
    BREATHING = "breathing"
    WAVE = "wave"
    RIPPLE = "ripple"
    REACTIVE = "reactive"
    RAINBOW = "rainbow"
    OFF = "off"


class KeyboardRGB:
    def __init__(self) -> None:
        self._brightness: int = 100
        self._effect: RGBEffect = RGBEffect.STATIC
        self._r: int = 0
        self._g: int = 212
        self._b: int = 255
        self._speed: int = 5
        self._device_path = Config.KEYBOARD_DEVICE_PATH
        self._static_device_path = "/dev/acer-gkbbl-static-0"
        self._wmi_path = Config.KEYBOARD_WMI_PATH

    def _availability_details(self) -> tuple[bool, str]:
        wmi_ok = os.path.exists(self._wmi_path)
        dev_ok = os.path.exists(self._device_path)

        if wmi_ok and dev_ok:
            return True, "Keyboard RGB device detected"
        if wmi_ok and not dev_ok:
            return (
                False,
                "WMI detected, but /dev/acer-gkbbl-0 not found. Load kernel module first.",
            )
        if not wmi_ok and dev_ok:
            return (
                False,
                "Device node found, but WMI path missing. Hardware interface not ready.",
            )
        return False, "Keyboard RGB interface not detected on this system"

    def _write_static(self, zone: int, r: int, g: int, b: int) -> bool:
        """Write 4-byte static color payload to /dev/acer-gkbbl-static-0."""
        if not os.path.exists(self._static_device_path):
            logger.warning("Static keyboard device '%s' not found.", self._static_device_path)
            return False

        try:
            if 1 <= zone <= 4:
                zone_mask = 1 << (zone - 1)
            else:
                zone_mask = 15  # All 4 zones (1|2|4|8)

            payload = bytes([zone_mask, int(r), int(g), int(b)])
            fd = os.open(self._static_device_path, os.O_WRONLY)
            try:
                res = os.write(fd, payload)
                return res == 4
            finally:
                os.close(fd)
        except Exception as exc:
            logger.warning("Failed writing static keyboard device '%s': %s", self._static_device_path, exc)
            return False

    def _write_main(
        self,
        mode: int,
        speed: int,
        brightness: int,
        direction: int,
        r: int,
        g: int,
        b: int,
    ) -> bool:
        """Write 16-byte control payload to /dev/acer-gkbbl-0."""
        available, message = self._availability_details()
        if not available:
            logger.warning(message)
            return False

        try:
            payload = bytearray(16)
            payload[0] = int(mode)
            payload[1] = int(speed)
            payload[2] = int(brightness)
            payload[3] = 8 if mode == 3 else 0
            payload[4] = int(direction) if direction > 0 else 1
            payload[5] = int(r)
            payload[6] = int(g)
            payload[7] = int(b)
            payload[9] = 1  # Apply/save bit required by facer driver

            fd = os.open(self._device_path, os.O_WRONLY)
            try:
                res = os.write(fd, bytes(payload))
                return res == 16
            finally:
                os.close(fd)
        except Exception as exc:
            logger.warning("Failed writing keyboard device '%s': %s", self._device_path, exc)
            return False

    def is_available(self) -> bool:
        available, _ = self._availability_details()
        return available

    def is_color_supported(self) -> bool:
        return self.is_available()

    def set_brightness(self, level: int) -> bool:
        self._brightness = max(0, min(100, int(level)))
        return self.set_effect(self._effect, speed=self._speed)

    def get_brightness(self) -> int:
        return self._brightness

    def set_color(self, r: int, g: int, b: int) -> bool:
        self._r, self._g, self._b = [max(0, min(255, int(v))) for v in (r, g, b)]
        self._effect = RGBEffect.STATIC
        ok1 = self._write_static(zone=0, r=self._r, g=self._g, b=self._b)
        ok2 = self._write_main(
            mode=0,
            speed=self._speed,
            brightness=self._brightness,
            direction=1,
            r=self._r,
            g=self._g,
            b=self._b,
        )
        return ok1 and ok2

    def set_color_zone(self, zone: int, r: int, g: int, b: int) -> bool:
        if not 1 <= int(zone) <= 4:
            logger.warning("Invalid keyboard zone: %s", zone)
            return False
        r, g, b = [max(0, min(255, int(v))) for v in (r, g, b)]
        self._effect = RGBEffect.STATIC
        ok1 = self._write_static(zone=zone, r=r, g=g, b=b)
        ok2 = self._write_main(
            mode=0,
            speed=self._speed,
            brightness=self._brightness,
            direction=1,
            r=self._r,
            g=self._g,
            b=self._b,
        )
        return ok1 and ok2

    def set_effect(self, effect: RGBEffect, speed: int = 5) -> bool:
        speed = max(1, min(9, int(speed)))
        self._effect = effect
        self._speed = speed

        if effect == RGBEffect.OFF:
            return self._write_main(
                mode=0,
                speed=0,
                brightness=0,
                direction=1,
                r=0,
                g=0,
                b=0,
            )

        mode = _MODE_MAP.get(effect.value, 0)
        if effect == RGBEffect.STATIC:
            ok1 = self._write_static(zone=0, r=self._r, g=self._g, b=self._b)
            ok2 = self._write_main(
                mode=0,
                speed=self._speed,
                brightness=self._brightness,
                direction=1,
                r=self._r,
                g=self._g,
                b=self._b,
            )
            return ok1 and ok2
        else:
            return self._write_main(
                mode=mode,
                speed=self._speed,
                brightness=self._brightness,
                direction=1,
                r=self._r,
                g=self._g,
                b=self._b,
            )

    def get_current_settings(self) -> dict[str, Any]:
        available, message = self._availability_details()
        return {
            "available": available,
            "color_supported": available,
            "status_message": message,
            "brightness": self._brightness,
            "effect": self._effect.value,
            "color_r": self._r,
            "color_g": self._g,
            "color_b": self._b,
            "speed": self._speed,
        }

    def turn_off(self) -> bool:
        return self.set_effect(RGBEffect.OFF, speed=1)