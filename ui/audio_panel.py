"""Audio Panel - Control output volume, mic volume, profile, and output device."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QSlider,
    QPushButton,
    QComboBox,
    QGroupBox,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont

THEME = {
    "accent": "#00d4ff",
    "fg_text": "#e0e0e0",
    "fg_secondary": "#b0b0b0",
    "bg_secondary": "#252525",
    "border": "#333333",
    "success": "#00ff88",
    "error": "#ff4444",
}

AUDIO_PROFILES = ["gaming", "music", "movie", "communication"]


class AudioPanel(QWidget):
    """Panel for audio controls."""

    volume_changed = pyqtSignal(float)
    microphone_volume_changed = pyqtSignal(float)
    mute_toggled = pyqtSignal(bool)
    profile_changed = pyqtSignal(str)
    default_output_changed = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self._muted = False
        self._init_ui()

    def _init_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(14)

        title = QLabel("Audio Control")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        root.addWidget(title)

        subtitle = QLabel("Pengaturan volume suara, sensitivitas mikrofon, profil preset audio, dan memilih output")
        subtitle.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
        root.addWidget(subtitle)

        output_group = self._group("Output Volume & Device")
        output_layout = QVBoxLayout(output_group)
        output_layout.setSpacing(10)

        volume_row = QHBoxLayout()
        volume_row.addWidget(QLabel("Volume:"))
        self.volume_slider = QSlider(Qt.Orientation.Horizontal)
        self.volume_slider.setRange(0, 100)
        self.volume_slider.setValue(50)
        self.volume_slider.valueChanged.connect(self._on_volume_slider)
        volume_row.addWidget(self.volume_slider, 1)
        self.volume_label = QLabel("50%")
        self.volume_label.setFixedWidth(44)
        self.volume_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        volume_row.addWidget(self.volume_label)
        output_layout.addLayout(volume_row)

        controls_row = QHBoxLayout()
        self.mute_button = QPushButton("Mute")
        self.mute_button.clicked.connect(self._on_toggle_mute)
        controls_row.addWidget(self.mute_button)

        controls_row.addWidget(QLabel("Profile:"))
        self.profile_combo = QComboBox()
        self.profile_combo.addItems([item.capitalize() for item in AUDIO_PROFILES])
        self.profile_combo.currentTextChanged.connect(self._on_profile_changed)
        controls_row.addWidget(self.profile_combo)
        controls_row.addStretch()
        output_layout.addLayout(controls_row)

        output_device_row = QHBoxLayout()
        output_device_row.addWidget(QLabel("Output Device:"))
        self.output_combo = QComboBox()
        self.output_combo.currentIndexChanged.connect(self._on_output_device_changed)
        output_device_row.addWidget(self.output_combo, 1)
        output_layout.addLayout(output_device_row)

        root.addWidget(output_group)

        mic_group = self._group("Microphone")
        mic_layout = QVBoxLayout(mic_group)
        mic_row = QHBoxLayout()
        mic_row.addWidget(QLabel("Mic Volume:"))
        self.mic_slider = QSlider(Qt.Orientation.Horizontal)
        self.mic_slider.setRange(0, 100)
        self.mic_slider.setValue(50)
        self.mic_slider.valueChanged.connect(self._on_mic_slider)
        mic_row.addWidget(self.mic_slider, 1)
        self.mic_label = QLabel("50%")
        self.mic_label.setFixedWidth(44)
        self.mic_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        mic_row.addWidget(self.mic_label)
        mic_layout.addLayout(mic_row)

        root.addWidget(mic_group)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
        root.addWidget(self.status_label)

        root.addStretch()

    def _group(self, title: str) -> QGroupBox:
        group = QGroupBox(title)
        group.setStyleSheet(
            f"""
            QGroupBox {{
                color: {THEME['fg_text']};
                border: 1px solid {THEME['border']};
                border-radius: 4px;
                padding-top: 8px;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                left: 8px;
                padding: 0 3px;
            }}
            """
        )
        return group

    def _on_volume_slider(self, value: int) -> None:
        self.volume_label.setText(f"{value}%")
        self.volume_changed.emit(float(value))

    def _on_mic_slider(self, value: int) -> None:
        self.mic_label.setText(f"{value}%")
        self.microphone_volume_changed.emit(float(value))

    def _on_toggle_mute(self) -> None:
        self._muted = not self._muted
        self.mute_toggled.emit(self._muted)

    def _on_profile_changed(self, profile_label: str) -> None:
        self.profile_changed.emit(profile_label.strip().lower())

    def _on_output_device_changed(self, index: int) -> None:
        if index < 0:
            return
        device_id = self.output_combo.currentData()
        if not device_id:
            return
        self.default_output_changed.emit(str(device_id))

    def update(self, data: dict) -> None:
        _ = data

    def set_audio_state(
        self,
        volume_level: float,
        mic_level: float,
        profile: str,
        devices: list[dict],
        muted: bool | None = None,
    ) -> None:
        self.volume_slider.blockSignals(True)
        self.volume_slider.setValue(max(0, min(100, int(round(volume_level)))))
        self.volume_label.setText(f"{self.volume_slider.value()}%")
        self.volume_slider.blockSignals(False)

        self.mic_slider.blockSignals(True)
        self.mic_slider.setValue(max(0, min(100, int(round(mic_level)))))
        self.mic_label.setText(f"{self.mic_slider.value()}%")
        self.mic_slider.blockSignals(False)

        profile_key = profile.strip().lower() if isinstance(profile, str) else "gaming"
        if profile_key in AUDIO_PROFILES:
            self.profile_combo.blockSignals(True)
            self.profile_combo.setCurrentText(profile_key.capitalize())
            self.profile_combo.blockSignals(False)

        self._set_devices(devices)

        if muted is not None:
            self._muted = bool(muted)

        self.mute_button.setText("Unmute" if self._muted else "Mute")

    def _set_devices(self, devices: list[dict]) -> None:
        current_id = self.output_combo.currentData()
        self.output_combo.blockSignals(True)
        self.output_combo.clear()

        selected_index = -1
        for index, item in enumerate(devices):
            name = str(item.get("name", "Unknown"))
            device_id = str(item.get("id", ""))
            is_default = bool(item.get("is_default", False))
            label = f"{name} (default)" if is_default else name
            self.output_combo.addItem(label, device_id)
            if current_id and device_id == current_id:
                selected_index = index
            elif selected_index < 0 and is_default:
                selected_index = index

        if self.output_combo.count() > 0:
            self.output_combo.setCurrentIndex(max(0, selected_index))

        self.output_combo.blockSignals(False)

    def show_status(self, message: str, is_error: bool = False, duration_ms: int = 2200) -> None:
        color = THEME["error"] if is_error else THEME["success"]
        self.status_label.setStyleSheet(f"color: {color}; font-size: 9pt;")
        self.status_label.setText(message)
        if duration_ms > 0:
            QTimer.singleShot(duration_ms, lambda: self.status_label.setText(""))
