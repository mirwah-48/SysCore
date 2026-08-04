"""Fan Control Panel - Manage fan speeds with per-card controls."""

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QSlider, 
    QPushButton, QGroupBox, QScrollArea, QFrame
)
from PyQt6.QtCore import Qt, pyqtSignal, QTimer
from PyQt6.QtGui import QFont, QColor

# Theme colors (should match main_window.py)
THEME = {
    "accent": "#00d4ff",
    "fg_text": "#e0e0e0",
    "fg_secondary": "#b0b0b0",
    "bg_secondary": "#252525",
    "border": "#333333",
    "success": "#00ff00",
    "error": "#ff4444",
}


class FanCardWidget(QFrame):
    """A card widget for controlling a single fan."""
    
    apply_requested = pyqtSignal(int, float)  # fan_index, speed
    auto_requested = pyqtSignal(int)  # fan_index
    
    def __init__(self, fan_index: int, fan_name: str):
        super().__init__()
        self.fan_index = fan_index
        self.fan_name = fan_name
        self._user_interacting = False
        self._status_timer = None
        self._initialized = False  # Track if slider has been initialized
        self._user_set_speed = None  # Track if user has clicked Apply (pending operation)
        
        self.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Raised)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {THEME['bg_secondary']};
                border: 1px solid {THEME['border']};
                border-radius: 4px;
                padding: 12px;
            }}
        """)
        
        self._init_ui()
    
    def _init_ui(self):
        """Initialize fan card UI."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)
        
        # Fan name header
        name_font = QFont()
        name_font.setPointSize(11)
        name_font.setBold(True)
        name_label = QLabel(self.fan_name)
        name_label.setFont(name_font)
        layout.addWidget(name_label)
        
        # RPM display (large)
        rpm_layout = QHBoxLayout()
        rpm_layout.setSpacing(16)
        
        rpm_label_title = QLabel("Current Speed:")
        rpm_label_title.setStyleSheet(f"color: {THEME['fg_secondary']};")
        rpm_layout.addWidget(rpm_label_title)
        
        self.rpm_display = QLabel("-- RPM")
        rpm_font = QFont()
        rpm_font.setPointSize(16)
        rpm_font.setBold(True)
        self.rpm_display.setFont(rpm_font)
        self.rpm_display.setAlignment(Qt.AlignmentFlag.AlignRight)
        rpm_layout.addWidget(self.rpm_display)
        
        layout.addLayout(rpm_layout)
        
        # Target speed label
        target_layout = QHBoxLayout()
        target_layout.setSpacing(16)
        
        target_label_title = QLabel("Target:")
        target_label_title.setStyleSheet(f"color: {THEME['fg_secondary']};")
        target_layout.addWidget(target_label_title)
        
        self.target_label = QLabel("Target: --%")
        target_font = QFont()
        target_font.setPointSize(14)
        target_font.setBold(True)
        self.target_label.setFont(target_font)
        self.target_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        target_layout.addWidget(self.target_label)
        
        layout.addLayout(target_layout)
        
        # Slider row
        slider_layout = QHBoxLayout()
        slider_layout.setSpacing(8)
        
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setMinimum(0)
        self.slider.setMaximum(100)
        self.slider.setValue(0)  # Explicitly initialize to 0
        self.slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.slider.setTickInterval(10)
        self.slider.setToolTip("Geser untuk memilih target persentase kecepatan kipas (0% - 100%)")
        self.slider.sliderPressed.connect(self._on_slider_pressed)
        self.slider.sliderReleased.connect(self._on_slider_released)
        self.slider.valueChanged.connect(self._on_slider_value_changed)
        slider_layout.addWidget(self.slider)
        
        layout.addLayout(slider_layout)
        
        # Button row
        button_layout = QHBoxLayout()
        button_layout.setSpacing(8)
        
        self.apply_btn = QPushButton("Apply")
        self.apply_btn.setToolTip("Terapkan kecepatan kipas sesuai posisi slider ke layanan NBFC")
        self.apply_btn.clicked.connect(self._on_apply_clicked)
        button_layout.addWidget(self.apply_btn)
        
        self.auto_btn = QPushButton("Auto")
        self.auto_btn.setToolTip("Kembalikan kontrol kecepatan kipas ke mode otomatis (otomatisasi thermal OS/NBFC)")
        self.auto_btn.clicked.connect(self._on_auto_clicked)
        button_layout.addWidget(self.auto_btn)
        
        button_layout.addStretch()
        
        layout.addLayout(button_layout)
        
        # Status label
        self.status_label = QLabel("")
        self.status_label.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
        self.status_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.status_label)
    
    def _on_slider_pressed(self):
        """Handle slider press."""
        self._user_interacting = True
        self._update_percent_display()
    
    def _on_slider_released(self):
        """Handle slider release."""
        self._user_interacting = False
        self._update_percent_display()
    
    def _on_slider_value_changed(self):
        """Handle slider value change."""
        self._update_percent_display()
    
    def _update_percent_display(self):
        """Update percentage display (no longer used - label removed)."""
        # Percent label was removed, this method is now a no-op
        pass
    
    def _on_apply_clicked(self):
        """Handle Apply button click."""
        speed = self.slider.value()
        self._user_set_speed = speed  # Mark that user has set a speed
        self.apply_requested.emit(self.fan_index, float(speed))
    
    def _on_auto_clicked(self):
        """Handle Auto button click."""
        self._user_set_speed = None  # Reset since auto mode will manage it
        self.auto_requested.emit(self.fan_index)
    
    def update_display(self, current_speed: float, target_speed: float):
        """Update RPM display and slider position.
        
        Only update slider/target if user hasn't pending apply operation.
        
        Args:
            current_speed: Current speed in RPM
            target_speed: Target speed as percentage (0-100)
        """
        # Always update RPM from NBFC (real-time value)
        self.rpm_display.setText(f"{current_speed:.0f} RPM")
        
        # Only update slider/target if no pending user operation
        if self._user_set_speed is None:
            # Defensive conversion for target_speed (handle 0-1 decimal range)
            if target_speed < 0:
                target_speed = 0
            elif 0 < target_speed < 1:
                # Likely decimal format (0-1), convert to percentage
                target_speed = target_speed * 100
            elif target_speed > 100:
                target_speed = 100
            
            slider_value = int(round(target_speed))
            
            # Initialize slider on first update
            if not self._initialized:
                self.slider.blockSignals(True)
                self.slider.setValue(slider_value)
                self.slider.blockSignals(False)
                self._initialized = True
            
            # Always update target label
            self.target_label.setText(f"Target: {slider_value}%")
    
    def show_status(self, status_text: str, is_error: bool = False):
        """Show status message.
        
        Args:
            status_text: Status message to display
            is_error: True if error (red color, persistent)
        """
        color = THEME["error"] if is_error else THEME["success"]
        self.status_label.setStyleSheet(f"color: {color}; font-size: 9pt;")
        self.status_label.setText(status_text)
        
        # If success, auto-clear after 2 seconds and reset user_set_speed
        if not is_error:
            if self._status_timer:
                self._status_timer.stop()
            self._status_timer = QTimer()
            self._status_timer.setSingleShot(True)
            self._status_timer.timeout.connect(self._on_status_cleared)
            self._status_timer.start(2000)
    
    def _on_status_cleared(self):
        """Called when status message auto-clears."""
        self.status_label.setText("")
        self._user_set_speed = None  # Allow backend updates again
    
    def _clear_status(self):
        """Clear status message (no longer used - see _on_status_cleared)."""
        self.status_label.setText("")


class FanPanel(QWidget):
    """Panel for controlling fan speeds."""
    
    metrics_updated = pyqtSignal(dict)
    apply_speed_requested = pyqtSignal(int, float)  # fan_index, speed
    auto_mode_requested = pyqtSignal(int)  # fan_index
    
    def __init__(self):
        super().__init__()
        self._init_ui()
        self._current_data = {}
        self._fan_cards = {}
        self._fan_count = 0
    
    def _init_ui(self):
        """Initialize fan control UI."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(16)
        
        # Title & Subtitle
        title = QLabel("Fan Control")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        main_layout.addWidget(title)
        
        subtitle = QLabel("Pengaturan kecepatan dan pemantauan RPM kipas pendingin laptop via NBFC service")
        subtitle.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
        main_layout.addWidget(subtitle)
        
        # Scrollable content area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"QScrollArea {{ border: none; background-color: transparent; }}")
        
        self.scroll_widget = QWidget()
        self.content_layout = QVBoxLayout(self.scroll_widget)
        self.content_layout.setContentsMargins(0, 0, 0, 0)
        self.content_layout.setSpacing(12)
        
        # Warning / Placeholder Card for Unavailable NBFC Service
        self.warning_card = QFrame()
        self.warning_card.setStyleSheet(f"""
            QFrame {{
                background-color: {THEME['bg_secondary']};
                border: 1px solid {THEME['border']};
                border-radius: 6px;
                padding: 16px;
            }}
        """)
        warning_layout = QVBoxLayout(self.warning_card)
        warning_layout.setSpacing(10)
        
        self.warn_title = QLabel("⚠️ Layanan Kontrol Kipas (NBFC) Tidak Aktif / Dibatasi")
        self.warn_title.setStyleSheet(f"color: {THEME['error']}; font-weight: bold; font-size: 11pt;")
        warning_layout.addWidget(self.warn_title)
        
        self.warn_desc = QLabel(
            "Layanan NoteBook Fan Control (nbfc_service) tidak dapat diakses.\n\n"
            "📌 Kemungkinan Penyebab & Solusi:\n"
            "1. Service NBFC Belum Berjalan:\n"
            "   Jalankan perintah: sudo systemctl enable --now nbfc\n\n"
            "2. Memori EC Dibatasi oleh Secure Boot:\n"
            "   Pada sistem dengan Secure Boot aktif, Kernel Lockdown melarang penulisan ke Embedded Controller (EC).\n"
            "   Solusi: Matikan Secure Boot di BIOS/UEFI atau gunakan profil manajemen daya ACPI otomatis bawaan OS.\n\n"
            "3. Profil Laptop Belum Dikonfigurasi:\n"
            "   Jalankan perintah: nbfc config -a\n\n"
            "ℹ️ Catatan: Kipas laptop Anda tetap aman dan berjalan otomatis di tingkat hardware."
        )
        self.warn_desc.setWordWrap(True)
        self.warn_desc.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9.5pt;")
        warning_layout.addWidget(self.warn_desc)
        
        self.content_layout.addWidget(self.warning_card)
        self.content_layout.addStretch()
        scroll.setWidget(self.scroll_widget)
        main_layout.addWidget(scroll)
    
    def _build_fan_cards(self, fan_count: int):
        """Build fan card widgets.
        
        Args:
            fan_count: Number of fans
        """
        if self._fan_count == fan_count:
            return  # Already built
        
        # Clear existing widgets and disconnect signals
        for card in self._fan_cards.values():
            card.setParent(None)
        self._fan_cards.clear()
        
        self.warning_card.setVisible(False)
        
        # Build new cards with explicit index from range
        for fan_idx in range(fan_count):
            # Create card with correct index
            card = FanCardWidget(fan_idx, f"Fan {fan_idx + 1}")
            
            # Use explicit function to avoid lambda closure issues
            def make_apply_callback(idx):
                # FanCard emits (fan_index, speed); keep both args to avoid value shift.
                return lambda _fan_index, speed: self.apply_speed_requested.emit(idx, speed)
            
            def make_auto_callback(idx):
                return lambda _fan_index: self.auto_mode_requested.emit(idx)
            
            card.apply_requested.connect(make_apply_callback(fan_idx))
            card.auto_requested.connect(make_auto_callback(fan_idx))
            
            # Store card with index as key
            self._fan_cards[fan_idx] = card
            self.content_layout.insertWidget(fan_idx, card)
        
        # Thermal targets section
        self._build_thermal_targets()
        
        self._fan_count = fan_count
    
    def _build_thermal_targets(self):
        """Build thermal targets section."""
        # Remove old thermal section if exists
        if hasattr(self, 'thermal_group'):
            self.thermal_group.setParent(None)
        
        self.thermal_group = QGroupBox("Thermal Targets")
        self.thermal_group.setStyleSheet(f"""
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
        
        thermal_layout = QVBoxLayout(self.thermal_group)
        thermal_layout.setSpacing(12)
        
        # CPU target
        cpu_row = QHBoxLayout()
        cpu_row.setSpacing(12)
        
        cpu_label = QLabel("CPU Target:")
        cpu_row.addWidget(cpu_label)
        
        self.cpu_target_slider = QSlider(Qt.Orientation.Horizontal)
        self.cpu_target_slider.setMinimum(60)
        self.cpu_target_slider.setMaximum(95)
        self.cpu_target_slider.setValue(80)
        self.cpu_target_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.cpu_target_slider.setTickInterval(5)
        cpu_row.addWidget(self.cpu_target_slider)
        
        self.cpu_target_label = QLabel("80°C")
        self.cpu_target_label.setFixedWidth(40)
        self.cpu_target_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.cpu_target_slider.valueChanged.connect(
            lambda v: self.cpu_target_label.setText(f"{v}°C")
        )
        cpu_row.addWidget(self.cpu_target_label)
        
        thermal_layout.addLayout(cpu_row)
        
        # GPU target
        gpu_row = QHBoxLayout()
        gpu_row.setSpacing(12)
        
        gpu_label = QLabel("GPU Target:")
        gpu_row.addWidget(gpu_label)
        
        self.gpu_target_slider = QSlider(Qt.Orientation.Horizontal)
        self.gpu_target_slider.setMinimum(60)
        self.gpu_target_slider.setMaximum(95)
        self.gpu_target_slider.setValue(80)
        self.gpu_target_slider.setTickPosition(QSlider.TickPosition.TicksBelow)
        self.gpu_target_slider.setTickInterval(5)
        gpu_row.addWidget(self.gpu_target_slider)
        
        self.gpu_target_label = QLabel("80°C")
        self.gpu_target_label.setFixedWidth(40)
        self.gpu_target_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.gpu_target_slider.valueChanged.connect(
            lambda v: self.gpu_target_label.setText(f"{v}°C")
        )
        gpu_row.addWidget(self.gpu_target_label)
        
        thermal_layout.addLayout(gpu_row)
        
        # Insert before stretch
        self.content_layout.insertWidget(self.content_layout.count() - 1, self.thermal_group)
    
    def update(self, data: dict):
        """Update fan panel with new data.
        
        Args:
            data: Dictionary containing 'fans' key with list of fan info
        """
        self._current_data = data
        fans = data.get("fans", [])
        
        if not fans:
            # Show warning card and clear fan cards if service is down
            self.warning_card.setVisible(True)
            if hasattr(self, 'thermal_group') and self.thermal_group:
                self.thermal_group.setVisible(False)
            for card in self._fan_cards.values():
                card.setVisible(False)
            
            error_msg = data.get("fans_error")
            if error_msg:
                self.warn_title.setText(f"⚠️ Kontrol Kipas (NBFC) Tidak Aktif ({data.get('fans_service_status', 'Unavailable')})")
            return
        
        # Fans data available -> show fan cards
        self.warning_card.setVisible(False)
        if hasattr(self, 'thermal_group') and self.thermal_group:
            self.thermal_group.setVisible(True)
        
        fan_count = len(fans)
        if not self._fan_cards:
            self._build_fan_cards(fan_count)
        
        # Update display for each fan
        for i, fan in enumerate(fans):
            if i in self._fan_cards:
                self._fan_cards[i].setVisible(True)
                if isinstance(fan, dict):
                    current_speed = fan.get("current_speed", 0)
                    target_speed = fan.get("target_speed", 0)
                else:
                    current_speed = getattr(fan, "current_speed", 0)
                    target_speed = getattr(fan, "target_speed", 0)
                
                self._fan_cards[i].update_display(current_speed, target_speed)
        
        self.metrics_updated.emit(data)
    
    def show_fan_status(self, fan_index: int, status_text: str, is_error: bool = False):
        """Show status message for a fan.
        
        Args:
            fan_index: Index of the fan
            status_text: Status message
            is_error: True if error (persistent), False if success (auto-clear)
        """
        if fan_index in self._fan_cards:
            self._fan_cards[fan_index].show_status(status_text, is_error)
