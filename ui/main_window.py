"""SysCORE Main Window - Desktop application for system management."""

import sys
import httpx
from typing import Dict, Any

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QListWidget,
    QListWidgetItem, QStackedWidget, QLabel, QMessageBox
)
from PyQt6.QtCore import QTimer, pyqtSignal
from PyQt6.QtGui import QIcon, QFont

from backend.config import Config
from ui.dashboard_panel import DashboardPanel
from ui.fan_panel import FanPanel
from ui.settings_panel import SettingsPanel
from ui.keyboard_panel import KeyboardPanel
from ui.audio_panel import AudioPanel
from ui.devices_panel import DevicesPanel
from ui.resource_panels import CpuPanel, GpuPanel, MemoryPanel, StoragePanel

# Theme color definitions
THEME = {
    "bg_main": "#1e1e1e",
    "bg_secondary": "#252525",
    "fg_text": "#e0e0e0",
    "fg_secondary": "#b0b0b0",
    "accent": "#00d4ff",
    "error": "#ff4444",
    "success": "#00ff00",
    "header_bg": "#0a0a0a",
    "sidebar_bg": "#1a1a1a",
    "border": "#333333",
}


class MainWindow(QMainWindow):
    """Main application window with dashboard and system controls."""
    
    # Signals
    metrics_fetched = pyqtSignal(dict)
    backend_status_changed = pyqtSignal(bool)  # True = OK, False = Error
    
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{Config.APP_NAME} {Config.APP_VERSION}")
        self.setWindowIcon(self._create_app_icon())
        
        # HTTP client
        self.http_client = httpx.Client(timeout=5.0)
        self.api_base_url = f"http://{Config.API_HOST}:{Config.API_PORT}/api"
        
        # State tracking
        self._backend_ok = False
        self._consecutive_failures = 0
        self._current_panel_index = 0
        self._panels = {}
        self._status_dot_timer = None
        self._status_message_duration = 2000  # ms
        
        # Initialize UI
        self._init_ui()
        self._check_backend_connection()
        
        # Start polling timer
        self.poll_timer = QTimer(self)
        self.poll_timer.timeout.connect(self._on_poll_tick)
        self.poll_timer.start(int(Config.POLL_INTERVAL_SEC * 1000))
    
    def _init_ui(self):
        """Initialize main window UI layout."""
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        main_layout = QVBoxLayout(central_widget)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)
        
        # Header
        self._init_header(main_layout)
        
        # Content area (sidebar + panels)
        content_layout = QHBoxLayout()
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)
        
        self._init_sidebar(content_layout)
        self._init_panels(content_layout)
        
        main_layout.addLayout(content_layout, 1)
        
        # Footer
        self._init_footer(main_layout)
        
        # Apply theme
        central_widget.setStyleSheet(f"""
            QMainWindow, QWidget {{
                background-color: {THEME['bg_main']};
                color: {THEME['fg_text']};
            }}
            QLabel {{
                color: {THEME['fg_text']};
            }}
        """)
        
        self.resize(1000, 700)
    
    def _init_header(self, parent_layout):
        """Create header with app name and status."""
        header = QWidget()
        header.setFixedHeight(40)
        header.setStyleSheet(f"background-color: {THEME['header_bg']}; border-bottom: 1px solid {THEME['border']};")
        
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 0, 16, 0)
        
        # App name
        app_name = QLabel(Config.APP_NAME)
        app_font = QFont()
        app_font.setBold(True)
        app_font.setPointSize(11)
        app_name.setFont(app_font)
        header_layout.addWidget(app_name)
        
        header_layout.addStretch()
        
        # Status indicator
        status_layout = QHBoxLayout()
        status_layout.setSpacing(8)
        
        # Status dot
        self.status_dot = QLabel("●")
        self.status_dot.setStyleSheet(f"color: {THEME['error']}; font-size: 16px;")
        status_layout.addWidget(self.status_dot)
        
        # Status text
        self.status_text = QLabel("Connecting...")
        status_layout.addWidget(self.status_text)
        
        # Laptop / Device Model Badge
        self.device_badge = QLabel("")
        self.device_badge.setStyleSheet(f"""
            QLabel {{
                color: {THEME['accent']};
                background-color: {THEME['bg_secondary']};
                border: 1px solid {THEME['border']};
                border-radius: 4px;
                padding: 2px 8px;
                font-size: 9pt;
                font-weight: bold;
            }}
        """)
        self.device_badge.setVisible(False)
        status_layout.addWidget(self.device_badge)
        
        header_layout.addLayout(status_layout)
        
        parent_layout.addWidget(header)
    
    def _init_sidebar(self, parent_layout):
        """Create left sidebar with navigation."""
        sidebar = QWidget()
        sidebar.setFixedWidth(160)
        sidebar.setStyleSheet(f"background-color: {THEME['sidebar_bg']}; border-right: 1px solid {THEME['border']};")
        
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(0, 0, 0, 0)
        sidebar_layout.setSpacing(0)
        
        # Navigation list
        self.nav_list = QListWidget()
        self.nav_list.setStyleSheet(f"""
            QListWidget {{
                border: none;
                background-color: {THEME['sidebar_bg']};
            }}
            QListWidget::item {{
                padding: 10px;
                border: none;
            }}
            QListWidget::item:selected {{
                background-color: {THEME['accent']};
                color: #000;
            }}
        """)
        
        self.nav_items = [
            "Dashboard", "CPU", "GPU", "Memory", "Storage",
            "Fans", "Keyboard", "Audio",
            "Devices", "Settings"
        ]
        
        for item_name in self.nav_items:
            item = QListWidgetItem(item_name)
            self.nav_list.addItem(item)
        
        self.nav_list.itemClicked.connect(self._on_nav_clicked)
        self.nav_list.setCurrentRow(0)  # Select Dashboard by default
        sidebar_layout.addWidget(self.nav_list)
        
        parent_layout.addWidget(sidebar)
    
    def _init_panels(self, parent_layout):
        """Create stackable content panels."""
        self.stacked_widget = QStackedWidget()
        
        # Create panels in sidebar order: Dashboard, CPU, GPU, Memory, Storage, Fans, Keyboard, Audio, Devices, Settings
        # This mapping ensures sidebar row index matches stacked_widget index
        panel_definitions = [
            ("Dashboard", DashboardPanel()),
            ("CPU", CpuPanel()),
            ("GPU", GpuPanel()),
            ("Memory", MemoryPanel()),
            ("Storage", StoragePanel()),
            ("Fans", FanPanel()),
            ("Keyboard", KeyboardPanel()),
            ("Audio", AudioPanel()),
            ("Devices", DevicesPanel()),
            ("Settings", SettingsPanel()),
        ]
        
        for panel_name, panel_widget in panel_definitions:
            self._panels[panel_name] = panel_widget
            self.stacked_widget.addWidget(panel_widget)
            
            # Connect signals for specific panels
            if panel_name == "Fans":
                panel_widget.apply_speed_requested.connect(self._on_apply_fan_speed)
                panel_widget.auto_mode_requested.connect(self._on_apply_fan_auto)
            elif panel_name == "Keyboard":                                                    # ← tambah di sini
                panel_widget.brightness_changed.connect(self._on_brightness_changed)
                panel_widget.effect_changed.connect(self._on_keyboard_effect_changed)
                panel_widget.color_changed.connect(self._on_keyboard_color_changed)
                panel_widget.zone_color_changed.connect(self._on_keyboard_zone_changed)
            elif panel_name == "Audio":
                panel_widget.volume_changed.connect(self._on_audio_volume_changed)
                panel_widget.microphone_volume_changed.connect(self._on_audio_microphone_volume_changed)
                panel_widget.mute_toggled.connect(self._on_audio_mute_toggled)
                panel_widget.profile_changed.connect(self._on_audio_profile_changed)
                panel_widget.default_output_changed.connect(self._on_audio_default_output_changed)
            elif panel_name == "Settings":
                panel_widget.poll_interval_changed.connect(self._on_poll_interval_changed)
                panel_widget.brightness_changed.connect(self._on_brightness_changed)
        
        parent_layout.addWidget(self.stacked_widget)
    
    def _init_footer(self, parent_layout):
        """Create footer with version and NBFC status."""
        footer = QWidget()
        footer.setFixedHeight(28)
        footer.setStyleSheet(f"background-color: {THEME['header_bg']}; border-top: 1px solid {THEME['border']};")
        
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(16, 0, 16, 0)
        
        # Version
        version = QLabel(f"v{Config.APP_VERSION}")
        version.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
        footer_layout.addWidget(version)
        
        footer_layout.addStretch()
        
        # System uptime
        self.uptime_label = QLabel("Uptime: --")
        self.uptime_label.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
        footer_layout.addWidget(self.uptime_label)
        
        footer_layout.addSpacing(16)
        
        # NBFC status
        self.nbfc_status = QLabel("NBFC: --")
        self.nbfc_status.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
        footer_layout.addWidget(self.nbfc_status)
        
        parent_layout.addWidget(footer)
    
    def _check_backend_connection(self):
        """Check if backend is reachable, show dialog if not."""
        try:
            response = self.http_client.get(f"{self.api_base_url}/status", timeout=2.0)
            if response.status_code == 200:
                self._set_backend_status(True)
                return
        except Exception:
            pass
        
        # Backend not reachable
        reply = QMessageBox.critical(
            self,
            "Backend Connection Error",
            "Backend tidak dapat dijangkau.\nPastikan server sudah berjalan di http://127.0.0.1:8765",
            QMessageBox.StandardButton.Retry | QMessageBox.StandardButton.Exit
        )
        
        if reply == QMessageBox.StandardButton.Retry:
            self._check_backend_connection()
        else:
            sys.exit(1)
    
    def _on_poll_tick(self):
        """Poll backend for new metrics."""
        try:
            status_response = self.http_client.get(f"{self.api_base_url}/status", timeout=2.0)

            if status_response.status_code != 200:
                self._on_poll_failure()
                return

            data = status_response.json()

            # Fans data + service status
            try:
                fans_response = self.http_client.get(f"{self.api_base_url}/fans", timeout=2.0)
                if fans_response.status_code == 200:
                    fans_data = fans_response.json()
                    data["fans"] = fans_data.get("fans", [])
                    data["fan_count"] = fans_data.get("fan_count", 0)
                    data["fans_service_status"] = fans_data.get("service_status", "Running")
                else:
                    data["fans"] = []
                    data["fan_count"] = 0
                    data["fans_service_status"] = "Unavailable"
                    data["fans_error"] = f"Layanan NBFC tidak tersedia (HTTP {fans_response.status_code})"
            except Exception as exc:
                data["fans"] = []
                data["fan_count"] = 0
                data["fans_service_status"] = "Error"
                data["fans_error"] = f"Gagal terhubung ke layanan NBFC: {exc}"

            # Battery
            try:
                battery_response = self.http_client.get(f"{self.api_base_url}/power/battery", timeout=2.0)
                if battery_response.status_code == 200:
                    data["battery"] = battery_response.json()
            except Exception:
                pass

            # Keyboard settings
            try:
                kb_response = self.http_client.get(f"{self.api_base_url}/keyboard/settings", timeout=2.0)
                if kb_response.status_code == 200:
                    data["keyboard"] = kb_response.json()
            except Exception:
                pass

            # Audio devices for Devices panel and audio selection status.
            try:
                audio_devices_response = self.http_client.get(
                    f"{self.api_base_url}/audio/devices", timeout=2.0
                )
                if audio_devices_response.status_code == 200:
                    data["audio_devices"] = audio_devices_response.json()
            except Exception:
                pass

            self._consecutive_failures = 0
            self._set_backend_status(True)
            self._update_panels(data)

            current_panel = self.nav_items[self.stacked_widget.currentIndex()]
            if current_panel == "Audio":
                self._refresh_audio_panel()
        except Exception:
            self._on_poll_failure()

    
    def _on_poll_failure(self):
        """Handle polling failure."""
        self._consecutive_failures += 1
        
        if self._consecutive_failures >= 3:
            self._set_backend_status(False)
            self.nbfc_status.setText("NBFC: --")
        
        # Retry in 5 seconds
        if self._consecutive_failures > 0 and self._consecutive_failures % 5 == 0:
            QTimer.singleShot(5000, self._on_poll_tick)
    
    def _set_backend_status(self, is_ok: bool):
        """Update backend status indicator."""
        if self._backend_ok == is_ok:
            return
        
        self._backend_ok = is_ok
        
        if is_ok:
            self.status_dot.setStyleSheet(f"color: {THEME['accent']}; font-size: 16px;")
            self.status_text.setText("Connected")
            self.device_badge.setVisible(True)
            self._consecutive_failures = 0
        else:
            self.status_dot.setStyleSheet(f"color: {THEME['error']}; font-size: 16px;")
            self.status_text.setText("Disconnected")
            self.device_badge.setVisible(False)
        
        self.backend_status_changed.emit(is_ok)
    
    def _update_panels(self, data: dict):
        """Update active panel with new data."""
        # Update device model badge in header if available
        device_model = data.get("device_model", "")
        if device_model:
            self.device_badge.setText(f"💻 {device_model}")
            self.device_badge.setVisible(self._backend_ok)

        for panel_widget in self._panels.values():
            try:
                panel_widget.update(data)
            except Exception:
                # Keep global polling loop resilient if one panel fails to render update.
                pass
        
        # Also update footer info
        if "cpu" in data:
            cpu = data["cpu"]
            temp = cpu.get("temp_celsius", 0)
            self.uptime_label.setText(f"CPU: {temp:.1f}°C")
        
        service_status = data.get("fans_service_status")
        if service_status:
            self.nbfc_status.setText(f"NBFC: {service_status}")
        else:
            self._fetch_nbfc_status()
    
    def _fetch_nbfc_status(self):
        """Fetch NBFC status from backend and update footer."""
        try:
            response = self.http_client.get(f"{self.api_base_url}/fans")
            if response.status_code == 200:
                data = response.json()
                service_status = data.get("service_status", "Unknown")
                self.nbfc_status.setText(f"NBFC: {service_status}")
        except Exception:
            # Silently ignore errors
            pass
    
    def _on_nav_clicked(self, item):
        """Handle sidebar navigation click."""
        index = self.nav_list.row(item)
        self.stacked_widget.setCurrentIndex(index)
        self._current_panel_index = index

        panel_name = self.nav_items[index]
        if panel_name == "Audio":
            self._refresh_audio_panel()
    
    def _on_apply_fan_speed(self, fan_index: int, speed: float):
        """Apply fan speed setting."""
        try:
            response = self.http_client.post(
                f"{self.api_base_url}/fans/{fan_index}/speed",
                json={"speed": speed}
            )
            
            if response.status_code == 200:
                # Show success message in fan panel
                fan_panel = self._panels.get("Fans")
                if fan_panel:
                    fan_panel.show_fan_status(fan_index, "✓ Diterapkan", is_error=False)
            else:
                fan_panel = self._panels.get("Fans")
                if fan_panel:
                    fan_panel.show_fan_status(fan_index, "✗ Gagal", is_error=True)
        
        except Exception:
            fan_panel = self._panels.get("Fans")
            if fan_panel:
                fan_panel.show_fan_status(fan_index, "✗ Error", is_error=True)
    
    def _on_apply_fan_auto(self, fan_index: int):
        """Apply fan auto mode setting."""
        try:
            response = self.http_client.post(
                f"{self.api_base_url}/fans/{fan_index}/auto",
                json={}
            )
            
            if response.status_code == 200:
                fan_panel = self._panels.get("Fans")
                if fan_panel:
                    fan_panel.show_fan_status(fan_index, "✓ Auto Mode", is_error=False)
            else:
                fan_panel = self._panels.get("Fans")
                if fan_panel:
                    fan_panel.show_fan_status(fan_index, "✗ Gagal", is_error=True)
        
        except Exception:
            fan_panel = self._panels.get("Fans")
            if fan_panel:
                fan_panel.show_fan_status(fan_index, "✗ Error", is_error=True)
    
    def _on_poll_interval_changed(self, interval_sec: float):
        """Handle polling interval change."""
        self.poll_timer.setInterval(int(interval_sec * 1000))
    
    def _on_brightness_changed(self, level: int):
        """Handle keyboard brightness change."""
        try:
            response = self.http_client.post(
                f"{self.api_base_url}/keyboard/brightness",
                json={"level": level}
            )
            
            if response.status_code != 200:
                self._show_temp_status("✗ Brightness error", 3000)
                keyboard_panel = self._panels.get("Keyboard")
                if keyboard_panel:
                    keyboard_panel.show_status("Brightness gagal diterapkan", is_error=True)
                return

            keyboard_panel = self._panels.get("Keyboard")
            if keyboard_panel:
                keyboard_panel.show_status("Brightness diterapkan", is_error=False)
        except Exception as exc:
            self._show_temp_status(f"✗ Error: {str(exc)}", 3000)
    
    def _show_temp_status(self, message: str, duration_ms: int):
        """Show temporary status message."""
        self.status_text.setText(message)
        
        if duration_ms > 0:
            QTimer.singleShot(duration_ms, lambda: self.status_text.setText("Connected"))
    
    def _create_app_icon(self):
        """Create application icon."""
        # Simple icon - could be replaced with actual icon file
        return QIcon()
    
    def closeEvent(self, event):
        """Cleanup on window close."""
        self.poll_timer.stop()
        self.http_client.close()
        super().closeEvent(event)

    
    def _on_keyboard_effect_changed(self, effect: str, speed: int):
        """Kirim efek ke API."""
        keyboard_panel = self._panels.get("Keyboard")
        try:
            response = self.http_client.post(
                f"{self.api_base_url}/keyboard/effect",
                json={"effect": effect, "speed": speed},
                timeout=2.0,
            )
            if response.status_code != 200:
                if keyboard_panel:
                    keyboard_panel.show_status("Gagal set efek", is_error=True)
                return

            payload = response.json()
            if payload.get("success", False):
                if keyboard_panel:
                    keyboard_panel.show_status("Efek diterapkan", is_error=False)
            else:
                if keyboard_panel:
                    keyboard_panel.show_status(payload.get("note", "Efek tidak didukung"), is_error=True)
        except Exception:
            if keyboard_panel:
                keyboard_panel.show_status("Error koneksi API efek", is_error=True)
 
    def _on_keyboard_color_changed(self, r: int, g: int, b: int):
        """Kirim warna global ke API."""
        keyboard_panel = self._panels.get("Keyboard")
        try:
            response = self.http_client.post(
                f"{self.api_base_url}/keyboard/color",
                json={"r": r, "g": g, "b": b},
                timeout=2.0,
            )
            if response.status_code != 200:
                if keyboard_panel:
                    keyboard_panel.show_status("Gagal set warna global", is_error=True)
                return

            payload = response.json()
            if payload.get("success", False):
                if keyboard_panel:
                    keyboard_panel.show_status("Warna global diterapkan", is_error=False)
            else:
                if keyboard_panel:
                    keyboard_panel.show_status(payload.get("note", "Warna global tidak didukung"), is_error=True)
        except Exception:
            if keyboard_panel:
                keyboard_panel.show_status("Error koneksi API warna", is_error=True)
 
    def _on_keyboard_zone_changed(self, zone: int, r: int, g: int, b: int):
        """Kirim warna zona ke API."""
        keyboard_panel = self._panels.get("Keyboard")
        try:
            response = self.http_client.post(
                f"{self.api_base_url}/keyboard/zone",
                json={"zone": zone, "r": r, "g": g, "b": b},
                timeout=2.0,
            )
            if response.status_code != 200:
                if keyboard_panel:
                    keyboard_panel.show_status(f"Gagal set warna Zona {zone}", is_error=True)
                return

            payload = response.json()
            if payload.get("success", False):
                if keyboard_panel:
                    keyboard_panel.show_status(f"Zona {zone} diterapkan", is_error=False)
            else:
                if keyboard_panel:
                    keyboard_panel.show_status(payload.get("note", "Warna zona tidak didukung"), is_error=True)
        except Exception:
            if keyboard_panel:
                keyboard_panel.show_status("Error koneksi API zona", is_error=True)

    def _refresh_audio_panel(self):
        audio_panel = self._panels.get("Audio")
        if not audio_panel:
            return

        try:
            volume_response = self.http_client.get(f"{self.api_base_url}/audio/volume", timeout=2.0)
            mic_response = self.http_client.get(
                f"{self.api_base_url}/audio/microphone-volume", timeout=2.0
            )
            profile_response = self.http_client.get(f"{self.api_base_url}/audio/profile", timeout=2.0)
            devices_response = self.http_client.get(f"{self.api_base_url}/audio/devices", timeout=2.0)

            volume_level = 0.0
            mic_level = 0.0
            profile = "gaming"
            devices: list[Dict[str, Any]] = []

            if volume_response.status_code == 200:
                volume_level = float(volume_response.json().get("level", 0.0))
            if mic_response.status_code == 200:
                mic_level = float(mic_response.json().get("level", 0.0))
            if profile_response.status_code == 200:
                profile = str(profile_response.json().get("profile", "gaming"))
            if devices_response.status_code == 200:
                devices = devices_response.json()

            audio_panel.set_audio_state(
                volume_level=volume_level,
                mic_level=mic_level,
                profile=profile,
                devices=devices,
            )
        except Exception:
            audio_panel.show_status("Gagal memuat status audio", is_error=True)

    def _on_audio_volume_changed(self, level: float):
        audio_panel = self._panels.get("Audio")
        try:
            response = self.http_client.post(
                f"{self.api_base_url}/audio/volume",
                json={"level": float(level)},
                timeout=2.0,
            )
            if response.status_code == 200:
                if audio_panel:
                    audio_panel.show_status("Volume diterapkan", is_error=False)
            else:
                if audio_panel:
                    audio_panel.show_status("Gagal set volume", is_error=True)
        except Exception:
            if audio_panel:
                audio_panel.show_status("Error koneksi volume", is_error=True)

    def _on_audio_microphone_volume_changed(self, level: float):
        audio_panel = self._panels.get("Audio")
        try:
            response = self.http_client.post(
                f"{self.api_base_url}/audio/microphone-volume",
                json={"level": float(level)},
                timeout=2.0,
            )
            if response.status_code == 200:
                if audio_panel:
                    audio_panel.show_status("Mic volume diterapkan", is_error=False)
            else:
                if audio_panel:
                    audio_panel.show_status("Gagal set mic volume", is_error=True)
        except Exception:
            if audio_panel:
                audio_panel.show_status("Error koneksi mic", is_error=True)

    def _on_audio_mute_toggled(self, muted: bool):
        audio_panel = self._panels.get("Audio")
        try:
            response = self.http_client.post(
                f"{self.api_base_url}/audio/mute",
                params={"muted": muted},
                timeout=2.0,
            )
            if response.status_code == 200:
                state_text = "Mute ON" if muted else "Mute OFF"
                if audio_panel:
                    audio_panel.show_status(state_text, is_error=False)
            else:
                if audio_panel:
                    audio_panel.show_status("Gagal ubah mute", is_error=True)
        except Exception:
            if audio_panel:
                audio_panel.show_status("Error koneksi mute", is_error=True)

    def _on_audio_profile_changed(self, profile: str):
        audio_panel = self._panels.get("Audio")
        try:
            response = self.http_client.post(
                f"{self.api_base_url}/audio/profile",
                json={"profile": profile},
                timeout=2.0,
            )
            if response.status_code == 200:
                if audio_panel:
                    audio_panel.show_status(f"Profile: {profile}", is_error=False)
            else:
                if audio_panel:
                    audio_panel.show_status("Gagal set profile", is_error=True)
        except Exception:
            if audio_panel:
                audio_panel.show_status("Error koneksi profile", is_error=True)

    def _on_audio_default_output_changed(self, device_id: str):
        audio_panel = self._panels.get("Audio")
        try:
            response = self.http_client.post(
                f"{self.api_base_url}/audio/default-output",
                json={"device_id": device_id},
                timeout=2.0,
            )
            if response.status_code == 200:
                if audio_panel:
                    audio_panel.show_status("Output device diterapkan", is_error=False)
            else:
                if audio_panel:
                    audio_panel.show_status("Gagal set output device", is_error=True)
        except Exception:
            if audio_panel:
                audio_panel.show_status("Error koneksi output device", is_error=True)

if __name__ == "__main__":
    from PyQt6.QtWidgets import QApplication
    
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
