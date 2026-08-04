"""Dashboard Panel - System overview with stats cards, mini graphs, and profile buttons."""

from collections import deque
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QGridLayout, QFrame,
    QProgressBar, QPushButton, QButtonGroup, QScrollArea
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QColor, QIcon, QPainter, QPen


# Theme colors (should match main_window.py)
THEME = {
    "accent": "#00d4ff",
    "fg_text": "#e0e0e0",
    "fg_secondary": "#b0b0b0",
    "bg_secondary": "#252525",
    "border": "#333333",
    "success": "#00ff00",
    "warning": "#ffaa00",
    "error": "#ff4444",
}


class MiniGraphWidget(QWidget):
    """Custom widget for drawing mini graphs with history data."""
    
    def __init__(self, max_points: int = 30, color: str = THEME["accent"]):
        super().__init__()
        self.setFixedHeight(50)
        self.max_points = max_points
        self.color = QColor(color)
        self.history = deque(maxlen=max_points)
        self.min_val = 0.0
        self.max_val = 100.0
    
    def add_value(self, value: float):
        """Add a new data point to history."""
        self.history.append(max(0, min(self.max_val, value)))
        self.update()  # Trigger repaint
    
    def paintEvent(self, event):
        """Draw the mini graph."""
        if len(self.history) < 2:
            return
        
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        
        width = self.width()
        height = self.height()
        
        # Draw background
        painter.fillRect(0, 0, width, height, QColor(THEME["bg_secondary"]))
        
        # Draw border
        pen = QPen(QColor(THEME["border"]))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.drawRect(0, 0, width - 1, height - 1)
        
        # Draw graph line
        pen = QPen(self.color)
        pen.setWidth(2)
        painter.setPen(pen)
        
        # Calculate points
        x_step = width / (self.max_points - 1) if self.max_points > 1 else width
        x_offset = 0
        
        history_list = list(self.history)
        for i in range(len(history_list) - 1):
            # Normalize to 0-1 range
            val1 = history_list[i] / self.max_val if self.max_val > 0 else 0
            val2 = history_list[i + 1] / self.max_val if self.max_val > 0 else 0
            
            # Flip Y (top = high value)
            y1 = int(height - (val1 * height))
            y2 = int(height - (val2 * height))
            
            x1 = int(x_offset)
            x2 = int(x_offset + x_step)
            
            painter.drawLine(x1, y1, x2, y2)
            x_offset += x_step
        
        painter.end()


class StatCard(QFrame):
    """A card widget displaying a single statistic with color warning."""
    
    def __init__(self, title: str, unit: str = "", warning_threshold: float = None,
                 critical_threshold: float = None):
        super().__init__()
        self.setFrameStyle(QFrame.Shape.StyledPanel | QFrame.Shadow.Raised)
        self.setStyleSheet(f"""
            QFrame {{
                background-color: {THEME['bg_secondary']};
                border: 1px solid {THEME['border']};
                border-radius: 4px;
                padding: 12px;
            }}
        """)
        
        self.title_text = title
        self.unit = unit
        self.warning_threshold = warning_threshold
        self.critical_threshold = critical_threshold
        self.current_value = 0.0
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(4)
        
        # Title label (small)
        self.title_label = QLabel(title)
        title_font = QFont()
        title_font.setPointSize(9)
        self.title_label.setFont(title_font)
        self.title_label.setStyleSheet(f"color: {THEME['fg_secondary']};")
        layout.addWidget(self.title_label)
        
        # Value label (large)
        self.value_label = QLabel("--")
        value_font = QFont()
        value_font.setPointSize(18)
        value_font.setBold(True)
        self.value_label.setFont(value_font)
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.value_label)
        
        # Sub-info label
        self.sub_label = QLabel("")
        sub_font = QFont()
        sub_font.setPointSize(8)
        self.sub_label.setFont(sub_font)
        self.sub_label.setStyleSheet(f"color: {THEME['fg_secondary']};")
        self.sub_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        layout.addWidget(self.sub_label)
    
    def set_value(self, value: float, sub_text: str = ""):
        """Update value and color based on thresholds."""
        self.current_value = value
        self.value_label.setText(f"{value:.1f}{self.unit}")
        self.sub_label.setText(sub_text)
        
        # Determine color
        color = THEME["fg_text"]  # Default normal color
        
        if self.critical_threshold and value > self.critical_threshold:
            color = THEME["error"]
        elif self.warning_threshold and value > self.warning_threshold:
            color = THEME["warning"]
        
        self.value_label.setStyleSheet(f"color: {color};")


class MonitorWidget(QWidget):
    """A monitor widget with title, progress bar, and mini graph."""
    
    def __init__(self, title: str, unit: str = "%", color: str = THEME["accent"]):
        super().__init__()
        self.title_text = title
        self.unit = unit
        self.color = color
        
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(6)
        
        # Title row
        title_layout = QHBoxLayout()
        self.title_label = QLabel(title)
        title_font = QFont()
        title_font.setPointSize(10)
        title_font.setBold(True)
        self.title_label.setFont(title_font)
        title_layout.addWidget(self.title_label)
        
        self.value_label = QLabel("0%")
        title_layout.addStretch()
        title_layout.addWidget(self.value_label)
        
        layout.addLayout(title_layout)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setMinimum(0)
        self.progress_bar.setMaximum(100)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet(f"""
            QProgressBar {{
                border: 1px solid {THEME['border']};
                border-radius: 4px;
                background-color: {THEME['bg_secondary']};
            }}
            QProgressBar::chunk {{
                background-color: {color};
            }}
        """)
        layout.addWidget(self.progress_bar)
        
        # Mini graph
        self.graph = MiniGraphWidget(max_points=30, color=color)
        layout.addWidget(self.graph)
    
    def update_value(self, value: float):
        """Update progress and graph."""
        value = max(0, min(100, value))
        self.value_label.setText(f"{value:.1f}{self.unit}")
        self.progress_bar.setValue(int(value))
        self.graph.add_value(value)


class DashboardPanel(QWidget):
    """Main dashboard showing system stats overview with cards and monitors."""
    
    metrics_updated = pyqtSignal(dict)
    
    def __init__(self):
        super().__init__()
        self._init_ui()
        self._current_data = {}
    
    def _init_ui(self):
        """Initialize dashboard UI."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(16, 16, 16, 16)
        main_layout.setSpacing(16)
        
        # Title & Subtitle
        title = QLabel("Dashboard")
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title.setFont(title_font)
        main_layout.addWidget(title)
        
        subtitle = QLabel("Overview pemantauan status sistem dan beban hardware secara real-time")
        subtitle.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
        main_layout.addWidget(subtitle)
        
        # Scrollable content area
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(f"QScrollArea {{ border: none; background-color: transparent; }}")
        
        scroll_widget = QWidget()
        scroll_layout = QVBoxLayout(scroll_widget)
        scroll_layout.setContentsMargins(0, 0, 0, 0)
        scroll_layout.setSpacing(16)
        
        # Stats cards grid
        self._init_stats_cards(scroll_layout)
        
        # Monitor rows
        self._init_monitor_rows(scroll_layout)
        
        scroll_layout.addStretch()
        scroll.setWidget(scroll_widget)
        main_layout.addWidget(scroll)
    
    def _init_stats_cards(self, parent_layout):
        """Create stats cards grid."""
        cards_label = QLabel("System Status Overview")
        cards_font = QFont()
        cards_font.setPointSize(11)
        cards_font.setBold(True)
        cards_label.setFont(cards_font)
        cards_label.setToolTip("Ringkasan kondisi suhu, beban kerja hardware, dan kapasitas baterai terkini")
        parent_layout.addWidget(cards_label)
        
        grid = QGridLayout()
        grid.setSpacing(12)
        
        # CPU Temp (warning at 85°C, critical at 92°C)
        self.cpu_temp_card = StatCard("CPU Temperature", "°C", warning_threshold=85, critical_threshold=92)
        self.cpu_temp_card.setToolTip("Suhu keseluruhan chip prosesor (CPU Package id 0)")
        grid.addWidget(self.cpu_temp_card, 0, 0)
        
        # CPU Load
        self.cpu_load_card = StatCard("CPU Load", "%")
        self.cpu_load_card.setToolTip("Persentase total penggunaan komputasi CPU saat ini")
        grid.addWidget(self.cpu_load_card, 0, 1)
        
        # Battery Status
        self.battery_card = StatCard("Battery Level", "%")
        self.battery_card.setToolTip("Kapasitas baterai, status pengisian (Charging/Discharging), dan kesehatan baterai")
        grid.addWidget(self.battery_card, 0, 2)
        
        # GPU Temp (same thresholds)
        self.gpu_temp_card = StatCard("GPU Temperature", "°C", warning_threshold=85, critical_threshold=92)
        self.gpu_temp_card.setToolTip("Suhu pemroses grafis (GPU NVIDIA) saat ini")
        grid.addWidget(self.gpu_temp_card, 1, 0)
        
        # GPU Load
        self.gpu_load_card = StatCard("GPU Load", "%")
        self.gpu_load_card.setToolTip("Persentase pemakaian pemrosesan GPU dan alokasi VRAM")
        grid.addWidget(self.gpu_load_card, 1, 1)
        
        parent_layout.addLayout(grid)
    
    def _init_monitor_rows(self, parent_layout):
        """Create monitor rows with progress bars and graphs."""
        monitors_label = QLabel("Real-time Monitoring Graphs")
        monitors_font = QFont()
        monitors_font.setPointSize(11)
        monitors_font.setBold(True)
        monitors_label.setFont(monitors_font)
        monitors_label.setToolTip("Grafik riwayat pemantauan real-time untuk CPU, GPU, RAM, dan Jaringan")
        parent_layout.addWidget(monitors_label)
        
        # Row 1: CPU Usage | GPU Usage
        row1 = QHBoxLayout()
        row1.setSpacing(12)
        
        self.cpu_usage_monitor = MonitorWidget("CPU Usage", "%", THEME["accent"])
        self.cpu_usage_monitor.setToolTip("Grafik aktivitas beban pemrosesan CPU")
        row1.addWidget(self.cpu_usage_monitor)
        
        self.gpu_usage_monitor = MonitorWidget("GPU Usage", "%", THEME["accent"])
        self.gpu_usage_monitor.setToolTip("Grafik aktivitas pembebanan chip grafik GPU")
        row1.addWidget(self.gpu_usage_monitor)
        
        parent_layout.addLayout(row1)
        
        # Row 2: RAM Usage | Network
        row2 = QHBoxLayout()
        row2.setSpacing(12)
        
        self.ram_usage_monitor = MonitorWidget("RAM Usage", "%", THEME["accent"])
        self.ram_usage_monitor.setToolTip("Grafik persentase penggunaan memori RAM sistem")
        row2.addWidget(self.ram_usage_monitor)
        
        self.net_monitor = MonitorWidget("Network", "Mbps", THEME["accent"])
        self.net_monitor.setToolTip("Grafik kecepatan rata-rata transfer data jaringan (Download/Upload)")
        self.net_monitor.graph.max_val = 1000.0  # Higher max for network
        row2.addWidget(self.net_monitor)
        
        parent_layout.addLayout(row2)
    
    def update(self, data: dict):
        """Update dashboard with new metrics data.
        
        Args:
            data: Dictionary with keys: cpu, gpu, ram, storage, network, battery
        """
        self._current_data = data
        
        # Update CPU stats
        if "cpu" in data:
            cpu = data["cpu"]
            temp = cpu.get("temp_celsius", 0)
            load = cpu.get("load_percent", 0)
            
            self.cpu_temp_card.set_value(temp, f"Load: {load:.0f}%")
            self.cpu_load_card.set_value(load)
            self.cpu_usage_monitor.update_value(load)
        
        # Update GPU stats
        if "gpu" in data:
            gpu = data["gpu"]
            if gpu.get("available", False):
                temp = gpu.get("temp_celsius", 0)
                load = gpu.get("load_percent", 0)
                vram_used = gpu.get("vram_used_gb", 0)
                vram_total = gpu.get("vram_total_gb", 1)
                vram_percent = (vram_used / vram_total * 100) if vram_total > 0 else 0
                
                self.gpu_temp_card.set_value(temp, f"VRAM: {vram_used:.1f}/{vram_total:.1f}GB")
                self.gpu_load_card.set_value(load)
                self.gpu_usage_monitor.update_value(load)

        # Update Battery stats
        if "battery" in data and data["battery"]:
            battery = data["battery"]
            percent = battery.get("percent", 0)
            charging = battery.get("charging", False)
            health = battery.get("health_percent", 100)
            status_text = "Charging" if charging else "Discharging"
            self.battery_card.set_value(percent, f"Status: {status_text} | Health: {health:.0f}%")
        else:
            self.battery_card.set_value(0, "N/A")
        
        # Update RAM stats
        if "ram" in data:
            ram = data["ram"]
            used_percent = ram.get("percent", 0)
            used_gb = ram.get("used_gb", 0)
            total_gb = ram.get("total_gb", 1)
            
            self.ram_usage_monitor.update_value(used_percent)
        
        # Update Network stats
        if "network" in data:
            net = data["network"]
            download = net.get("download_mbps", 0)
            upload = net.get("upload_mbps", 0)
            # Use average for display
            total_net = (download + upload) / 2
            self.net_monitor.update_value(min(total_net, 1000))  # Cap at 1000 Mbps for graph
        
        self.metrics_updated.emit(data)
