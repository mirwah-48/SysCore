"""Devices Panel - Unified hardware and service availability overview."""

from __future__ import annotations

from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QLabel,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

THEME = {
    "accent": "#00d4ff",
    "fg_text": "#e0e0e0",
    "fg_secondary": "#b0b0b0",
    "bg_secondary": "#252525",
    "border": "#333333",
    "success": "#00ff88",
    "warning": "#ffaa00",
    "error": "#ff4444",
}


def _status_text(is_ok: bool, ok_text: str = "Available", fail_text: str = "Unavailable") -> str:
    return f"{ok_text}" if is_ok else f"{fail_text}"


class DevicesPanel(QWidget):
    """Panel for showing hardware/service detection and quick status summary."""

    def __init__(self):
        super().__init__()
        self._init_ui()

    def _init_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        title = QLabel("Devices & Services")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        root.addWidget(title)

        subtitle = QLabel("Status ketersediaan layanan sistem, hardware GPU, fan control, dan modul terhubung")
        subtitle.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
        root.addWidget(subtitle)

        summary_card = QFrame()
        summary_card.setStyleSheet(
            f"""
            QFrame {{
                background-color: {THEME['bg_secondary']};
                border: 1px solid {THEME['border']};
                border-radius: 6px;
            }}
            """
        )
        summary_layout = QGridLayout(summary_card)
        summary_layout.setHorizontalSpacing(16)
        summary_layout.setVerticalSpacing(8)

        self.device_model_label = QLabel("Device Model: Detecting...")
        self.nbfc_label = QLabel("NBFC Service: --")
        self.fans_label = QLabel("Fans: --")
        self.gpu_label = QLabel("GPU: --")
        self.keyboard_label = QLabel("Keyboard RGB: --")
        self.audio_label = QLabel("Audio Devices: --")
        self.battery_label = QLabel("Battery: --")
        self.dgpu_label = QLabel("dGPU-only: --")
        self.power_mode_label = QLabel("Power Mode: --")

        labels = [
            self.device_model_label,
            self.nbfc_label,
            self.fans_label,
            self.gpu_label,
            self.keyboard_label,
            self.audio_label,
            self.battery_label,
            self.dgpu_label,
            self.power_mode_label,
        ]
        for index, label in enumerate(labels):
            label.setStyleSheet(f"color: {THEME['fg_text']};")
            summary_layout.addWidget(label, index // 2, index % 2)

        root.addWidget(summary_card)

        availability_card = QFrame()
        availability_card.setStyleSheet(
            f"""
            QFrame {{
                background-color: {THEME['bg_secondary']};
                border: 1px solid {THEME['border']};
                border-radius: 6px;
            }}
            """
        )
        availability_layout = QVBoxLayout(availability_card)
        availability_layout.setContentsMargins(12, 10, 12, 10)
        availability_layout.setSpacing(8)

        availability_title = QLabel("Overall Availability")
        availability_title.setStyleSheet(f"color: {THEME['fg_secondary']};")
        availability_layout.addWidget(availability_title)

        self.availability_progress = QProgressBar()
        self.availability_progress.setRange(0, 100)
        self.availability_progress.setValue(0)
        availability_layout.addWidget(self.availability_progress)

        self.availability_text = QLabel("0/0 components available")
        self.availability_text.setStyleSheet(f"color: {THEME['fg_secondary']};")
        availability_layout.addWidget(self.availability_text)

        root.addWidget(availability_card)
        root.addStretch()

    def update(self, data: dict) -> None:
        device_model = str(data.get("device_model", "Unknown Device"))
        fans_service = str(data.get("fans_service_status", "Unknown"))
        fan_count = int(data.get("fan_count", 0))
        gpu = data.get("gpu", {}) if isinstance(data.get("gpu"), dict) else {}
        keyboard = data.get("keyboard", {}) if isinstance(data.get("keyboard"), dict) else {}
        battery = data.get("battery", {}) if isinstance(data.get("battery"), dict) else {}
        audio_devices = data.get("audio_devices", []) if isinstance(data.get("audio_devices"), list) else []
        dgpu_only = bool(data.get("dgpu_only", False))
        power_mode = str(data.get("power_mode", "--"))

        is_nbfc_ok = fans_service.lower() == "running"
        is_gpu_ok = bool(gpu.get("available", False))
        is_keyboard_ok = bool(keyboard.get("available", False))
        is_battery_ok = bool(battery)
        is_audio_ok = len(audio_devices) > 0

        self.device_model_label.setText(f"Device Model: {device_model}")
        self.nbfc_label.setText(f"NBFC Service: {_status_text(is_nbfc_ok, 'Running', fans_service)}")
        self.fans_label.setText(f"Fans: {fan_count}")
        self.gpu_label.setText(f"GPU: {_status_text(is_gpu_ok)}")
        self.keyboard_label.setText(f"Keyboard RGB: {_status_text(is_keyboard_ok)}")
        self.audio_label.setText(f"Audio Devices: {len(audio_devices)}")
        self.battery_label.setText(f"Battery: {_status_text(is_battery_ok, 'Detected', 'Not detected')}")
        self.dgpu_label.setText(f"dGPU-only: {'ON' if dgpu_only else 'OFF'}")
        self.power_mode_label.setText(f"Power Mode: {power_mode}")

        checks = [is_nbfc_ok, is_gpu_ok, is_keyboard_ok, is_battery_ok, is_audio_ok]
        available_count = sum(1 for item in checks if item)
        total_count = len(checks)
        availability_percent = int(round((available_count / total_count) * 100.0)) if total_count > 0 else 0

        self.availability_progress.setValue(max(0, min(100, availability_percent)))
        self.availability_text.setText(f"{available_count}/{total_count} components available")
