"""Keyboard RGB Panel - Control RGB keyboard lighting for Acer Nitro AN515-57."""

from __future__ import annotations

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider,
    QPushButton, QColorDialog, QGroupBox, QGridLayout,
    QComboBox, QFrame, QSizePolicy,
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QColor, QFont, QPainter, QBrush, QPen

THEME = {
    "bg_main":      "#1e1e1e",
    "bg_secondary": "#252525",
    "bg_card":      "#2a2a2a",
    "fg_text":      "#e0e0e0",
    "fg_secondary": "#b0b0b0",
    "accent":       "#00d4ff",
    "error":        "#ff4444",
    "success":      "#00ff88",
    "border":       "#333333",
    "btn_hover":    "#1a8fa8",
}

EFFECTS = ["static", "breathing", "wave", "ripple", "reactive", "rainbow", "off"]
EFFECT_LABELS = {
    "static":    "Static",
    "breathing": "Breathing",
    "wave":      "Wave",
    "ripple":    "Ripple",
    "reactive":  "Reactive",
    "rainbow":   "Rainbow",
    "off":       "Off",
}


# ── Colour swatch button ──────────────────────────────────────────────────────

class ColorSwatch(QPushButton):
    """Square button that shows a colour and opens a picker on click."""

    color_changed = pyqtSignal(int, int, int)   # r, g, b

    def __init__(self, label: str = "", color: QColor | None = None, parent=None):
        super().__init__(parent)
        self._color = color or QColor(255, 255, 255)
        self._label = label
        self.setFixedSize(48, 48)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.clicked.connect(self._pick_color)
        self._refresh_style()

    # public
    def set_color(self, color: QColor) -> None:
        self._color = color
        self._refresh_style()

    def get_color(self) -> QColor:
        return self._color

    # private
    def _pick_color(self):
        picked = QColorDialog.getColor(self._color, self, f"Pilih Warna {self._label}")
        if picked.isValid():
            self._color = picked
            self._refresh_style()
            self.color_changed.emit(picked.red(), picked.green(), picked.blue())

    def _refresh_style(self):
        r, g, b = self._color.red(), self._color.green(), self._color.blue()
        # Pick contrasting text colour
        brightness = (r * 299 + g * 587 + b * 114) / 1000
        text_color = "#000000" if brightness > 128 else "#ffffff"
        self.setStyleSheet(f"""
            QPushButton {{
                background-color: rgb({r},{g},{b});
                border: 2px solid {THEME['border']};
                border-radius: 6px;
                color: {text_color};
                font-size: 8pt;
                font-weight: bold;
            }}
            QPushButton:hover {{
                border: 2px solid {THEME['accent']};
            }}
        """)
        self.setText(self._label)


# ── Keyboard zone preview ─────────────────────────────────────────────────────

class ZonePreview(QWidget):
    """Visual preview of 4-zone keyboard layout."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(56)
        self.setMinimumWidth(340)
        self._zone_colors = [
            QColor(255, 255, 255),
            QColor(255, 255, 255),
            QColor(255, 255, 255),
            QColor(255, 255, 255),
        ]

    def set_zone_color(self, zone: int, color: QColor) -> None:
        """zone: 1-based index."""
        if 1 <= zone <= 4:
            self._zone_colors[zone - 1] = color
            self.update()

    def set_all_colors(self, color: QColor) -> None:
        self._zone_colors = [QColor(color) for _ in range(4)]
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        w = self.width()
        h = self.height()
        zone_w = (w - 30) // 4   # 4 zones + 3 gaps of 10px
        gap = 10
        zone_labels = ["Z1", "Z2", "Z3", "Z4"]

        for i, color in enumerate(self._zone_colors):
            x = i * (zone_w + gap)
            painter.setBrush(QBrush(color))
            painter.setPen(QPen(QColor(THEME["border"]), 1))
            painter.drawRoundedRect(x, 8, zone_w, h - 16, 6, 6)

            # label
            brightness = (color.red() * 299 + color.green() * 587 + color.blue() * 114) / 1000
            painter.setPen(QPen(QColor("#000" if brightness > 128 else "#fff"), 1))
            font = painter.font()
            font.setPointSize(8)
            font.setBold(True)
            painter.setFont(font)
            painter.drawText(x, 8, zone_w, h - 16, Qt.AlignmentFlag.AlignCenter, zone_labels[i])

        painter.end()


# ── Main Keyboard Panel ───────────────────────────────────────────────────────

class KeyboardPanel(QWidget):
    """Panel untuk kontrol RGB keyboard Acer Nitro AN515-57."""

    # Signals → MainWindow
    brightness_changed  = pyqtSignal(int)                    # level 0-100
    effect_changed      = pyqtSignal(str, int)               # effect, speed
    color_changed       = pyqtSignal(int, int, int)          # r, g, b
    zone_color_changed  = pyqtSignal(int, int, int, int)     # zone, r, g, b

    def __init__(self, parent=None):
        super().__init__(parent)
        self._available = False
        self._current_effect = "static"
        self._global_color = QColor(0, 212, 255)   # accent cyan default
        self._zone_colors  = [QColor(0, 212, 255)] * 4

        self._init_ui()
        self._apply_stylesheet()

    # ── UI Construction ───────────────────────────────────────────────────────

    def _init_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(20, 20, 20, 20)
        root.setSpacing(16)

        # Title & Subtitle row
        title_row = QHBoxLayout()
        title = QLabel("Keyboard RGB")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        title_row.addWidget(title)
        title_row.addStretch()

        self.status_badge = QLabel("● Tidak Tersedia")
        self.status_badge.setStyleSheet(f"color: {THEME['error']}; font-size: 10pt;")
        title_row.addWidget(self.status_badge)
        root.addLayout(title_row)

        subtitle = QLabel("Pengaturan warna, tingkat kecerahan, dan efek lampu LED RGB keyboard")
        subtitle.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
        root.addWidget(subtitle)

        # Separator
        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        sep.setStyleSheet(f"color: {THEME['border']};")
        root.addWidget(sep)

        # ── Zone preview ──
        preview_box = self._make_group("Preview Zona Keyboard")
        preview_box.setToolTip("Visualisasi pembagian 4 zona warna lampu LED latar keyboard")
        preview_layout = QVBoxLayout()

        self.zone_preview = ZonePreview()
        preview_layout.addWidget(self.zone_preview, alignment=Qt.AlignmentFlag.AlignCenter)
        preview_box.setLayout(preview_layout)
        root.addWidget(preview_box)

        # ── Brightness ──
        bright_box = self._make_group("Brightness (Kecerahan)")
        bright_layout = QHBoxLayout()

        bright_icon = QLabel("🔆")
        bright_layout.addWidget(bright_icon)

        self.brightness_slider = QSlider(Qt.Orientation.Horizontal)
        self.brightness_slider.setRange(0, 100)
        self.brightness_slider.setValue(100)
        self.brightness_slider.setTickInterval(10)
        self.brightness_slider.setToolTip("Geser untuk menyesuaikan kecerahan lampu keyboard (0% - 100%)")
        self.brightness_slider.valueChanged.connect(self._on_brightness_changed)
        bright_layout.addWidget(self.brightness_slider, 1)

        self.brightness_label = QLabel("100%")
        self.brightness_label.setFixedWidth(40)
        self.brightness_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        bright_layout.addWidget(self.brightness_label)

        bright_box.setLayout(bright_layout)
        root.addWidget(bright_box)

        # ── Effect ──
        effect_box = self._make_group("Efek Animasi")
        effect_layout = QVBoxLayout()
        effect_layout.setSpacing(12)

        # Effect selector buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self._effect_buttons: dict[str, QPushButton] = {}
        for eff in EFFECTS:
            btn = QPushButton(EFFECT_LABELS[eff])
            btn.setCheckable(True)
            btn.setProperty("effect", eff)
            btn.clicked.connect(self._on_effect_btn_clicked)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setFixedHeight(32)
            self._effect_buttons[eff] = btn
            btn_row.addWidget(btn)
        effect_layout.addLayout(btn_row)

        # Speed slider (hidden when static/off)
        speed_row = QHBoxLayout()
        speed_lbl = QLabel("Kecepatan:")
        speed_lbl.setStyleSheet(f"color: {THEME['fg_secondary']};")
        speed_row.addWidget(speed_lbl)

        self.speed_slider = QSlider(Qt.Orientation.Horizontal)
        self.speed_slider.setRange(1, 9)
        self.speed_slider.setValue(5)
        self.speed_slider.setTickInterval(1)
        self.speed_slider.valueChanged.connect(self._on_speed_changed)
        speed_row.addWidget(self.speed_slider, 1)

        self.speed_label = QLabel("5")
        self.speed_label.setFixedWidth(24)
        self.speed_label.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        speed_row.addWidget(self.speed_label)

        self.speed_row_widget = QWidget()
        self.speed_row_widget.setLayout(speed_row)
        effect_layout.addWidget(self.speed_row_widget)

        effect_box.setLayout(effect_layout)
        root.addWidget(effect_box)

        # ── Global colour ──
        color_box = self._make_group("Warna Global")
        color_layout = QHBoxLayout()
        color_layout.setSpacing(12)

        color_layout.addWidget(QLabel("Pilih warna:"))

        self.global_swatch = ColorSwatch("", self._global_color)
        self.global_swatch.color_changed.connect(self._on_global_color_changed)
        color_layout.addWidget(self.global_swatch)

        # Quick preset colours
        presets = [
            QColor(0, 212, 255),    # cyan
            QColor(255, 60, 60),    # red
            QColor(60, 255, 100),   # green
            QColor(255, 200, 0),    # yellow
            QColor(180, 60, 255),   # purple
            QColor(255, 140, 0),    # orange
            QColor(255, 255, 255),  # white
        ]
        for c in presets:
            dot = QPushButton()
            dot.setFixedSize(24, 24)
            dot.setCursor(Qt.CursorShape.PointingHandCursor)
            dot.setStyleSheet(f"""
                QPushButton {{
                    background-color: {c.name()};
                    border-radius: 12px;
                    border: 1px solid {THEME['border']};
                }}
                QPushButton:hover {{ border: 2px solid {THEME['accent']}; }}
            """)
            color = QColor(c)
            dot.clicked.connect(lambda _, col=color: self._apply_preset(col))
            color_layout.addWidget(dot)

        color_layout.addStretch()

        color_box.setLayout(color_layout)
        root.addWidget(color_box)

        # ── Per-zone colour ──
        zone_box = self._make_group("Warna Per Zona (Static Mode)")
        zone_grid = QGridLayout()
        zone_grid.setSpacing(12)

        self._zone_swatches: list[ColorSwatch] = []
        for z in range(1, 5):
            col_label = QLabel(f"Zona {z}")
            col_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
            col_label.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
            zone_grid.addWidget(col_label, 0, z - 1)

            swatch = ColorSwatch(f"Z{z}", self._zone_colors[z - 1])
            swatch.setProperty("zone", z)
            swatch.color_changed.connect(self._on_zone_color_changed)
            zone_grid.addWidget(swatch, 1, z - 1, alignment=Qt.AlignmentFlag.AlignCenter)
            self._zone_swatches.append(swatch)

        zone_note = QLabel("※ Zona hanya aktif di mode Static")
        zone_note.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 8pt;")
        zone_grid.addWidget(zone_note, 2, 0, 1, 4)

        zone_box.setLayout(zone_grid)
        root.addWidget(zone_box)

        root.addStretch()

        # Status bar
        self.status_label = QLabel("")
        self.status_label.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
        root.addWidget(self.status_label)

        # Set default effect button
        self._set_active_effect_btn("static")

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _make_group(self, title: str) -> QGroupBox:
        box = QGroupBox(title)
        box.setStyleSheet(f"""
            QGroupBox {{
                color: {THEME['fg_secondary']};
                border: 1px solid {THEME['border']};
                border-radius: 8px;
                margin-top: 12px;
                padding: 8px;
                font-size: 9pt;
            }}
            QGroupBox::title {{
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 6px;
                color: {THEME['accent']};
            }}
        """)
        return box

    def _set_active_effect_btn(self, effect: str):
        for eff, btn in self._effect_buttons.items():
            btn.setChecked(eff == effect)
            self._style_effect_btn(btn, eff == effect)

    def _style_effect_btn(self, btn: QPushButton, active: bool):
        if active:
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {THEME['accent']};
                    color: #000;
                    border: none;
                    border-radius: 6px;
                    font-weight: bold;
                    padding: 4px 8px;
                }}
            """)
        else:
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {THEME['bg_card']};
                    color: {THEME['fg_text']};
                    border: 1px solid {THEME['border']};
                    border-radius: 6px;
                    padding: 4px 8px;
                }}
                QPushButton:hover {{
                    border-color: {THEME['accent']};
                    color: {THEME['accent']};
                }}
            """)

    def _apply_stylesheet(self):
        self.setStyleSheet(f"""
            QWidget {{
                background-color: {THEME['bg_main']};
                color: {THEME['fg_text']};
            }}
            QSlider::groove:horizontal {{
                height: 4px;
                background: {THEME['border']};
                border-radius: 2px;
            }}
            QSlider::handle:horizontal {{
                background: {THEME['accent']};
                width: 14px;
                height: 14px;
                margin: -5px 0;
                border-radius: 7px;
            }}
            QSlider::sub-page:horizontal {{
                background: {THEME['accent']};
                border-radius: 2px;
            }}
        """)

    def _show_status(self, msg: str, ok: bool = True, duration_ms: int = 2500):
        color = THEME["success"] if ok else THEME["error"]
        self.status_label.setStyleSheet(f"color: {color}; font-size: 9pt;")
        self.status_label.setText(msg)
        if duration_ms > 0:
            QTimer.singleShot(duration_ms, lambda: self.status_label.setText(""))

    # ── Signal handlers ───────────────────────────────────────────────────────

    def _on_brightness_changed(self, value: int):
        self.brightness_label.setText(f"{value}%")
        self.brightness_changed.emit(value)

    def _on_effect_btn_clicked(self):
        btn = self.sender()
        effect = btn.property("effect")
        self._current_effect = effect
        self._set_active_effect_btn(effect)

        # Show/hide speed slider
        no_speed = effect in ("static", "off")
        self.speed_row_widget.setVisible(not no_speed)

        # Update zone preview
        if effect == "off":
            self.zone_preview.set_all_colors(QColor(40, 40, 40))
        else:
            self.zone_preview.set_all_colors(self._global_color)

        speed = self.speed_slider.value()
        self.effect_changed.emit(effect, speed)

    def _on_speed_changed(self, value: int):
        self.speed_label.setText(str(value))
        self.effect_changed.emit(self._current_effect, value)

    def _on_global_color_changed(self, r: int, g: int, b: int):
        self._global_color = QColor(r, g, b)
        self.zone_preview.set_all_colors(self._global_color)
        # Also update all zone swatches
        for swatch in self._zone_swatches:
            swatch.set_color(self._global_color)
        self._zone_colors = [QColor(r, g, b)] * 4
        self.color_changed.emit(r, g, b)

    def _apply_preset(self, color: QColor):
        self.global_swatch.set_color(color)
        self._on_global_color_changed(color.red(), color.green(), color.blue())

    def _on_zone_color_changed(self, r: int, g: int, b: int):
        swatch = self.sender()
        zone = swatch.property("zone")
        self._zone_colors[zone - 1] = QColor(r, g, b)
        self.zone_preview.set_zone_color(zone, QColor(r, g, b))
        self.zone_color_changed.emit(zone, r, g, b)

    # ── Public API (called by MainWindow) ─────────────────────────────────────

    def update(self, data: dict):
        """Update panel from API response data."""
        kb = data.get("keyboard", {})
        if not kb:
            return

        available = kb.get("available", False)
        self._available = available

        if available:
            self.status_badge.setText("● Tersedia")
            self.status_badge.setStyleSheet(f"color: {THEME['success']}; font-size: 10pt;")
        else:
            self.status_badge.setText("● Tidak Tersedia")
            self.status_badge.setStyleSheet(f"color: {THEME['error']}; font-size: 10pt;")

        status_message = str(kb.get("status_message", "")).strip()
        if status_message:
            self.status_label.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
            self.status_label.setText(status_message)

        # Sync brightness
        brightness = kb.get("brightness", 100)
        self.brightness_slider.blockSignals(True)
        self.brightness_slider.setValue(brightness)
        self.brightness_label.setText(f"{brightness}%")
        self.brightness_slider.blockSignals(False)

        # Sync effect
        effect = kb.get("effect", "static").lower()
        if effect in self._effect_buttons:
            self._current_effect = effect
            self._set_active_effect_btn(effect)
            no_speed = effect in ("static", "off")
            self.speed_row_widget.setVisible(not no_speed)

        # Sync colour
        r = kb.get("color_r", 0)
        g = kb.get("color_g", 0)
        b = kb.get("color_b", 0)
        if r or g or b:
            self._global_color = QColor(r, g, b)
            self.global_swatch.set_color(self._global_color)
            self.zone_preview.set_all_colors(self._global_color)

    def show_status(self, msg: str, is_error: bool = False):
        self._show_status(msg, ok=not is_error)
