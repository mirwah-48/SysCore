"""Settings Panel - Application settings, keyboard brightness, about, persistensy."""

import os
import json
from pathlib import Path

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider, 
    QCheckBox, QScrollArea, QGroupBox, QGridLayout, QPushButton,
    QMessageBox, QFileDialog
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont

from backend.config import Config

# Theme colors (should match main_window.py)
THEME = {
    "accent": "#00d4ff",
    "fg_text": "#e0e0e0",
    "fg_secondary": "#b0b0b0",
    "bg_secondary": "#252525",
    "border": "#333333",
}

# Settings file path
SETTINGS_DIR = Path.home() / ".config" / "syscore"
SETTINGS_FILE = SETTINGS_DIR / "settings.json"
AUTOSTART_DIR = Path.home() / ".config" / "autostart"
AUTOSTART_FILE = AUTOSTART_DIR / "syscore.desktop"


class SettingsPanel(QWidget):
    """Panel for application settings, keyboard controls, and system info."""
    
    metrics_updated = pyqtSignal(dict)
    poll_interval_changed = pyqtSignal(float)
    brightness_changed = pyqtSignal(int)
    nbfc_status_requested = pyqtSignal()  # Request MainWindow to fetch NBFC status
    
    def __init__(self):
        super().__init__()
        self._load_settings()
        self._init_ui()
        self._current_data = {}
    
    def _load_settings(self):
        """Load settings from JSON file."""
        self._settings = {
            "autostart": False,
            "minimize_tray": False,
            "osd_overlay": False,
            "notify_high_temp": True,
            "poll_interval": Config.POLL_INTERVAL_SEC,
            "brightness": 50,
        }
        
        if SETTINGS_FILE.exists():
            try:
                with open(SETTINGS_FILE, "r") as f:
                    loaded = json.load(f)
                    self._settings.update(loaded)
            except Exception as e:
                print(f"Error loading settings: {e}")
    
    def _save_settings(self):
        """Save settings to JSON file."""
        try:
            SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
            with open(SETTINGS_FILE, "w") as f:
                json.dump(self._settings, f, indent=2)
        except Exception as e:
            print(f"Error saving settings: {e}")
    
    def _init_ui(self):
        """Initialize settings UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(16)
        
        # Title & Subtitle
        title = QLabel("Settings")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        layout.addWidget(title)
        
        subtitle = QLabel("Konfigurasi aplikasi, interval polling data, dan preferensi otomatisasi")
        subtitle.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
        layout.addWidget(subtitle)
        
        # Scrollable area for settings
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"QScrollArea {{ border: none; background-color: transparent; }}")
        
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        scroll_layout.setSpacing(16)
        
        # Application section
        self._init_app_section(scroll_layout)
        
        # Polling section
        self._init_polling_section(scroll_layout)
        
        # Keyboard RGB section
        self._init_keyboard_section(scroll_layout)
        
        # About section
        self._init_about_section(scroll_layout)
        
        scroll_layout.addStretch()
        scroll.setWidget(scroll_widget)
        layout.addWidget(scroll)
    
    def _init_app_section(self, parent_layout):
        """Create application settings section."""
        app_group = QGroupBox("Application")
        app_group.setStyleSheet(f"""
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
        """)
        
        app_layout = QVBoxLayout(app_group)
        app_layout.setSpacing(12)
        
        # Autostart toggle
        self.autostart_toggle = QCheckBox("Run on system startup")
        self.autostart_toggle.setChecked(self._settings.get("autostart", False))
        self.autostart_toggle.toggled.connect(self._on_autostart_toggled)
        app_layout.addWidget(self.autostart_toggle)
        
        # Minimize to tray toggle
        self.tray_toggle = QCheckBox("Minimize to system tray")
        self.tray_toggle.setChecked(self._settings.get("minimize_tray", False))
        self.tray_toggle.toggled.connect(self._on_tray_toggled)
        app_layout.addWidget(self.tray_toggle)
        
        # OSD overlay toggle
        self.osd_toggle = QCheckBox("OSD overlay when gaming")
        self.osd_toggle.setChecked(self._settings.get("osd_overlay", False))
        self.osd_toggle.toggled.connect(self._on_osd_toggled)
        app_layout.addWidget(self.osd_toggle)
        
        # High temp notification toggle
        self.notify_toggle = QCheckBox("Notify on high temperature")
        self.notify_toggle.setChecked(self._settings.get("notify_high_temp", True))
        self.notify_toggle.toggled.connect(self._on_notify_toggled)
        app_layout.addWidget(self.notify_toggle)
        
        parent_layout.addWidget(app_group)
    
    def _init_polling_section(self, parent_layout):
        """Create polling settings section."""
        polling_group = QGroupBox("Data Polling")
        polling_group.setStyleSheet(f"""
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
        """)
        
        polling_layout = QHBoxLayout(polling_group)
        polling_layout.setSpacing(12)
        
        label = QLabel("Update Interval:")
        polling_layout.addWidget(label)
        
        self.poll_slider = QSlider(Qt.Orientation.Horizontal)
        self.poll_slider.setMinimum(1)  # 0.5 sec
        self.poll_slider.setMaximum(10)  # 5.0 sec
        self.poll_slider.setSingleStep(1)
        self.poll_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.poll_slider.setTickInterval(1)
        
        # Set initial value based on Config.POLL_INTERVAL_SEC
        initial_value = int((Config.POLL_INTERVAL_SEC - 0.5) / 0.5) + 1
        self.poll_slider.setValue(max(1, min(10, initial_value)))
        
        self.poll_slider.valueChanged.connect(self._on_poll_changed)
        polling_layout.addWidget(self.poll_slider)
        
        self.poll_label = QLabel(f"{Config.POLL_INTERVAL_SEC:.1f} sec")
        self.poll_label.setFixedWidth(60)
        self.poll_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        polling_layout.addWidget(self.poll_label)
        
        parent_layout.addWidget(polling_group)
    
    def _init_keyboard_section(self, parent_layout):
        """Create keyboard RGB settings section."""
        kbd_group = QGroupBox("Keyboard RGB")
        kbd_group.setStyleSheet(f"""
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
        """)
        
        kbd_layout = QVBoxLayout(kbd_group)
        kbd_layout.setSpacing(12)
        
        # Status label
        self.rgb_status = QLabel("Status: Tidak terdeteksi (brightness only)")
        self.rgb_status.setStyleSheet(f"color: {THEME['fg_secondary']};")
        kbd_layout.addWidget(self.rgb_status)
        
        # Brightness slider row
        brightness_row = QHBoxLayout()
        brightness_row.setSpacing(12)
        
        brightness_row.addWidget(QLabel("Brightness:"))
        
        self.brightness_slider = QSlider(Qt.Orientation.Horizontal)
        self.brightness_slider.setMinimum(0)
        self.brightness_slider.setMaximum(100)
        self.brightness_slider.setValue(self._settings.get("brightness", 50))
        self.brightness_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.brightness_slider.setTickInterval(10)
        self.brightness_slider.valueChanged.connect(self._on_brightness_changed)
        brightness_row.addWidget(self.brightness_slider)
        
        self.brightness_label = QLabel(f"{self._settings.get('brightness', 50)}%")
        self.brightness_label.setFixedWidth(40)
        self.brightness_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        brightness_row.addWidget(self.brightness_label)
        
        kbd_layout.addLayout(brightness_row)
        
        # Buttons row
        buttons_row = QHBoxLayout()
        buttons_row.setSpacing(8)
        
        self.off_backlight_btn = QPushButton("Matikan Backlight")
        self.off_backlight_btn.clicked.connect(self._on_backlight_off)
        buttons_row.addWidget(self.off_backlight_btn)
        
        buttons_row.addStretch()
        kbd_layout.addLayout(buttons_row)
        
        parent_layout.addWidget(kbd_group)
    
    def _init_about_section(self, parent_layout):
        """Create about section."""
        about_group = QGroupBox("About")
        about_group.setStyleSheet(f"""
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
        """)
        
        about_layout = QVBoxLayout(about_group)
        about_layout.setSpacing(10)
        
        # App info grid
        info_grid = QGridLayout()
        info_grid.setSpacing(8)
        
        # App name
        info_grid.addWidget(QLabel("Application:"), 0, 0)
        self.app_name_label = QLabel(Config.APP_NAME)
        self.app_name_label.setStyleSheet(f"color: {THEME['fg_text']};")
        info_grid.addWidget(self.app_name_label, 0, 1)
        
        # Version
        info_grid.addWidget(QLabel("Version:"), 1, 0)
        self.version_label = QLabel(f"v{Config.APP_VERSION}")
        self.version_label.setStyleSheet(f"color: {THEME['fg_text']};")
        info_grid.addWidget(self.version_label, 1, 1)
        
        # Config path
        info_grid.addWidget(QLabel("Config:"), 2, 0)
        self.config_path_label = QLabel(str(SETTINGS_FILE))
        self.config_path_label.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 8pt;")
        info_grid.addWidget(self.config_path_label, 2, 1)
        
        # NBFC status
        info_grid.addWidget(QLabel("NBFC Status:"), 3, 0)
        self.nbfc_status_label = QLabel("--")
        self.nbfc_status_label.setStyleSheet(f"color: {THEME['fg_secondary']};")
        info_grid.addWidget(self.nbfc_status_label, 3, 1)
        
        about_layout.addLayout(info_grid)
        
        # Buttons row
        buttons_row = QHBoxLayout()
        buttons_row.setSpacing(8)
        
        self.reload_config_btn = QPushButton("Reload Config")
        self.reload_config_btn.clicked.connect(self._on_reload_config)
        buttons_row.addWidget(self.reload_config_btn)
        
        self.reset_default_btn = QPushButton("Reset to Default")
        self.reset_default_btn.clicked.connect(self._on_reset_default)
        buttons_row.addWidget(self.reset_default_btn)
        
        buttons_row.addStretch()
        about_layout.addLayout(buttons_row)
        
        parent_layout.addWidget(about_group)
    
    def _on_autostart_toggled(self, checked: bool):
        """Handle autostart toggle."""
        self._settings["autostart"] = checked
        
        try:
            AUTOSTART_DIR.mkdir(parents=True, exist_ok=True)
            
            if checked:
                # Create .desktop file
                desktop_content = f"""[Desktop Entry]
Type=Application
Name={Config.APP_NAME}
Exec={__file__} main
Icon=
Terminal=False
Categories=System;Utility;
"""
                with open(AUTOSTART_FILE, "w") as f:
                    f.write(desktop_content)
            else:
                # Remove .desktop file
                if AUTOSTART_FILE.exists():
                    AUTOSTART_FILE.unlink()
            
            self._save_settings()
        except Exception as e:
            print(f"Error setting autostart: {e}")
            self.autostart_toggle.blockSignals(True)
            self.autostart_toggle.setChecked(not checked)
            self.autostart_toggle.blockSignals(False)
    
    def _on_tray_toggled(self, checked: bool):
        """Handle minimize to tray toggle."""
        self._settings["minimize_tray"] = checked
        self._save_settings()
    
    def _on_osd_toggled(self, checked: bool):
        """Handle OSD overlay toggle."""
        self._settings["osd_overlay"] = checked
        self._save_settings()
    
    def _on_notify_toggled(self, checked: bool):
        """Handle high temp notification toggle."""
        self._settings["notify_high_temp"] = checked
        self._save_settings()
    
    def _on_poll_changed(self):
        """Handle poll interval slider change."""
        value = self.poll_slider.value()
        # Convert slider value (1-10) to seconds (0.5-5.0)
        interval_sec = 0.5 + (value - 1) * 0.5
        
        self.poll_label.setText(f"{interval_sec:.1f} sec")
        
        # Update Config (Opsi B)
        Config.POLL_INTERVAL_SEC = interval_sec
        
        # Save to settings
        self._settings["poll_interval"] = interval_sec
        self._save_settings()
        
        # Emit signal to MainWindow
        self.poll_interval_changed.emit(interval_sec)
    
    def _on_brightness_changed(self):
        """Handle brightness slider change."""
        value = self.brightness_slider.value()
        self.brightness_label.setText(f"{value}%")
        
        # Save to settings
        self._settings["brightness"] = value
        self._save_settings()
        
        # Emit signal to MainWindow for API call
        self.brightness_changed.emit(value)
    
    def _on_backlight_off(self):
        """Handle backlight off button."""
        # Set brightness to 0
        self.brightness_slider.blockSignals(True)
        self.brightness_slider.setValue(0)
        self.brightness_slider.blockSignals(False)
        
        # Trigger brightness change
        self._on_brightness_changed()
    
    def _on_reload_config(self):
        """Handle reload config button."""
        try:
            self._load_settings()
            
            # Update UI with loaded settings
            self.autostart_toggle.setChecked(self._settings.get("autostart", False))
            self.tray_toggle.setChecked(self._settings.get("minimize_tray", False))
            self.osd_toggle.setChecked(self._settings.get("osd_overlay", False))
            self.notify_toggle.setChecked(self._settings.get("notify_high_temp", True))
            
            poll_val = self._settings.get("poll_interval", Config.POLL_INTERVAL_SEC)
            poll_slider_val = int((poll_val - 0.5) / 0.5) + 1
            self.poll_slider.setValue(max(1, min(10, poll_slider_val)))
            
            brightness_val = self._settings.get("brightness", 50)
            self.brightness_slider.setValue(brightness_val)
            
            QMessageBox.information(self, "Config Reloaded", "Configuration reloaded successfully!")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to reload config: {e}")
    
    def _on_reset_default(self):
        """Handle reset to default button."""
        reply = QMessageBox.question(
            self,
            "Reset to Default",
            "Are you sure you want to reset ALL settings to default?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel
        )
        
        if reply != QMessageBox.StandardButton.Yes:
            return
        
        try:
            # Reset settings dict
            self._settings = {
                "autostart": False,
                "minimize_tray": False,
                "osd_overlay": False,
                "notify_high_temp": True,
                "poll_interval": 1.2,
                "brightness": 50,
            }
            
            # Delete settings file
            if SETTINGS_FILE.exists():
                SETTINGS_FILE.unlink()
            
            # Update UI
            self.autostart_toggle.setChecked(False)
            self.tray_toggle.setChecked(False)
            self.osd_toggle.setChecked(False)
            self.notify_toggle.setChecked(True)
            self.poll_slider.setValue(2)  # 1.2 sec
            self.brightness_slider.setValue(50)
            
            QMessageBox.information(self, "Reset Complete", "Settings reset to default!")
        except Exception as e:
            QMessageBox.critical(self, "Error", f"Failed to reset settings: {e}")
    
    def update_nbfc_status(self, status_text: str):
        """Update NBFC status display (called from MainWindow).
        
        Args:
            status_text: Status text from API response
        """
        self.nbfc_status_label.setText(status_text)
    
    def update(self, data: dict):
        """Update settings panel with new data.
        
        Args:
            data: Dictionary with system info (fans might include service_status)
        """
        self._current_data = data

        # Update NBFC status from normalized polling payload.
        if "fans_service_status" in data:
            self.update_nbfc_status(str(data.get("fans_service_status", "--")))
        elif "fans" in data and isinstance(data["fans"], dict):
            status = data["fans"].get("service_status", "--")
            self.update_nbfc_status(status)
        
        self.metrics_updated.emit(data)
