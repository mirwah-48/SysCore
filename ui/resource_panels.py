"""Resource panels for CPU, GPU, Memory, and Storage details."""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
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
    "success": "#00ff00",
    "warning": "#ffaa00",
    "error": "#ff4444",
}


class _BasePanel(QWidget):
    def __init__(self, title: str, subtitle: str = ""):
        super().__init__()
        self._root = QVBoxLayout(self)
        self._root.setContentsMargins(16, 16, 16, 16)
        self._root.setSpacing(12)

        title_label = QLabel(title)
        title_font = QFont()
        title_font.setPointSize(14)
        title_font.setBold(True)
        title_label.setFont(title_font)
        self._root.addWidget(title_label)

        if subtitle:
            sub_label = QLabel(subtitle)
            sub_label.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 9pt;")
            self._root.addWidget(sub_label)

    def _make_card(self, title: str) -> tuple[QFrame, QVBoxLayout]:
        card = QFrame()
        card.setStyleSheet(
            f"""
            QFrame {{
                background-color: {THEME['bg_secondary']};
                border: 1px solid {THEME['border']};
                border-radius: 6px;
            }}
            """
        )
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        head = QLabel(title)
        head.setStyleSheet(f"color: {THEME['fg_secondary']}; font-size: 10pt;")
        layout.addWidget(head)
        return card, layout


class CpuPanel(_BasePanel):
    def __init__(self):
        super().__init__("CPU Detail", "Informasi mendalam suhu, frekuensi, beban total, dan beban per-core CPU")

        card, layout = self._make_card("Processor Status")

        self.temp_label = QLabel("Temperature: --")
        self.load_label = QLabel("Load: --")
        self.freq_label = QLabel("Frequency: --")
        self.power_label = QLabel("Power: --")
        self.cores_label = QLabel("Core Loads: --")

        for widget in (
            self.temp_label,
            self.load_label,
            self.freq_label,
            self.power_label,
            self.cores_label,
        ):
            widget.setStyleSheet(f"color: {THEME['fg_text']};")
            layout.addWidget(widget)

        self.load_progress = QProgressBar()
        self.load_progress.setRange(0, 100)
        layout.addWidget(self.load_progress)

        self._root.addWidget(card)
        self._root.addStretch()

    def update(self, data: dict) -> None:
        cpu = data.get("cpu")
        if not isinstance(cpu, dict):
            return

        temp = float(cpu.get("temp_celsius", 0.0))
        load = float(cpu.get("load_percent", 0.0))
        freq = float(cpu.get("freq_mhz", 0.0))
        power = float(cpu.get("power_watt", 0.0))
        core_loads = cpu.get("core_loads", [])

        self.temp_label.setText(f"Temperature: {temp:.1f} C")
        self.load_label.setText(f"Load: {load:.1f}%")
        self.freq_label.setText(f"Frequency: {freq:.0f} MHz")
        self.power_label.setText(f"Power: {power:.1f} W")

        if isinstance(core_loads, list) and core_loads:
            top = ", ".join(f"{float(value):.0f}%" for value in core_loads[:8])
            self.cores_label.setText(f"Core Loads: {top}")
        else:
            self.cores_label.setText("Core Loads: --")

        self.load_progress.setValue(max(0, min(100, int(round(load)))))


class GpuPanel(_BasePanel):
    def __init__(self):
        super().__init__("GPU Detail", "Informasi mendalam suhu, jam/clock, konsumsi daya, dan alokasi VRAM GPU")

        card, layout = self._make_card("Graphics Status")

        self.status_label = QLabel("Status: --")
        self.temp_label = QLabel("Temperature: --")
        self.load_label = QLabel("Load: --")
        self.vram_label = QLabel("VRAM: --")
        self.clock_label = QLabel("Clock: --")
        self.power_label = QLabel("Power: --")

        for widget in (
            self.status_label,
            self.temp_label,
            self.load_label,
            self.vram_label,
            self.clock_label,
            self.power_label,
        ):
            widget.setStyleSheet(f"color: {THEME['fg_text']};")
            layout.addWidget(widget)

        bars = QGridLayout()
        bars.setHorizontalSpacing(8)

        bars.addWidget(QLabel("GPU Load"), 0, 0)
        self.load_progress = QProgressBar()
        self.load_progress.setRange(0, 100)
        bars.addWidget(self.load_progress, 0, 1)

        bars.addWidget(QLabel("VRAM"), 1, 0)
        self.vram_progress = QProgressBar()
        self.vram_progress.setRange(0, 100)
        bars.addWidget(self.vram_progress, 1, 1)

        layout.addLayout(bars)
        self._root.addWidget(card)
        self._root.addStretch()

    def update(self, data: dict) -> None:
        gpu = data.get("gpu")
        if not isinstance(gpu, dict):
            return

        available = bool(gpu.get("available", False))
        self.status_label.setText("Status: Available" if available else "Status: Not Available")

        if not available:
            self.temp_label.setText("Temperature: --")
            self.load_label.setText("Load: --")
            self.vram_label.setText("VRAM: --")
            self.clock_label.setText("Clock: --")
            self.power_label.setText("Power: --")
            self.load_progress.setValue(0)
            self.vram_progress.setValue(0)
            return

        temp = float(gpu.get("temp_celsius", 0.0))
        load = float(gpu.get("load_percent", 0.0))
        vram_used = float(gpu.get("vram_used_gb", 0.0))
        vram_total = float(gpu.get("vram_total_gb", 0.0))
        clock = float(gpu.get("clock_mhz", 0.0))
        power = float(gpu.get("power_watt", 0.0))
        vram_percent = (vram_used / vram_total * 100.0) if vram_total > 0 else 0.0

        self.temp_label.setText(f"Temperature: {temp:.1f} C")
        self.load_label.setText(f"Load: {load:.1f}%")
        self.vram_label.setText(f"VRAM: {vram_used:.2f} / {vram_total:.2f} GB")
        self.clock_label.setText(f"Clock: {clock:.0f} MHz")
        self.power_label.setText(f"Power: {power:.1f} W")

        self.load_progress.setValue(max(0, min(100, int(round(load)))))
        self.vram_progress.setValue(max(0, min(100, int(round(vram_percent)))))


class MemoryPanel(_BasePanel):
    def __init__(self):
        super().__init__("Memory Detail", "Pemantauan kapasitas RAM terpakai dan ketersediaan memori sistem")

        card, layout = self._make_card("RAM Usage")

        self.used_label = QLabel("Used: --")
        self.total_label = QLabel("Total: --")
        self.percent_label = QLabel("Usage: --")

        for widget in (self.used_label, self.total_label, self.percent_label):
            widget.setStyleSheet(f"color: {THEME['fg_text']};")
            layout.addWidget(widget)

        self.ram_progress = QProgressBar()
        self.ram_progress.setRange(0, 100)
        layout.addWidget(self.ram_progress)

        self._root.addWidget(card)
        self._root.addStretch()

    def update(self, data: dict) -> None:
        ram = data.get("ram")
        if not isinstance(ram, dict):
            return

        used = float(ram.get("used_gb", 0.0))
        total = float(ram.get("total_gb", 0.0))
        percent = float(ram.get("percent", 0.0))

        self.used_label.setText(f"Used: {used:.2f} GB")
        self.total_label.setText(f"Total: {total:.2f} GB")
        self.percent_label.setText(f"Usage: {percent:.1f}%")
        self.ram_progress.setValue(max(0, min(100, int(round(percent)))))


class StoragePanel(_BasePanel):
    def __init__(self):
        super().__init__("Storage Detail", "Informasi penggunaan ruang disk dan daftar partisipan mount point")

        self.summary_card, summary_layout = self._make_card("Overview")
        self.summary_label = QLabel("No storage data")
        self.summary_label.setStyleSheet(f"color: {THEME['fg_text']};")
        summary_layout.addWidget(self.summary_label)

        self.total_progress = QProgressBar()
        self.total_progress.setRange(0, 100)
        summary_layout.addWidget(self.total_progress)

        self._root.addWidget(self.summary_card)

        self.devices_card, devices_layout = self._make_card("Devices")
        self.devices_label = QLabel("--")
        self.devices_label.setWordWrap(True)
        self.devices_label.setStyleSheet(f"color: {THEME['fg_text']};")
        devices_layout.addWidget(self.devices_label)

        self._root.addWidget(self.devices_card)
        self._root.addStretch()

    def update(self, data: dict) -> None:
        storage = data.get("storage")
        if not isinstance(storage, list):
            return

        if not storage:
            self.summary_label.setText("No storage data")
            self.devices_label.setText("--")
            self.total_progress.setValue(0)
            return

        total_used = 0.0
        total_size = 0.0
        lines: list[str] = []

        for item in storage[:6]:
            if not isinstance(item, dict):
                continue
            device = str(item.get("device", "unknown"))
            mountpoint = str(item.get("mountpoint", "-"))
            used = float(item.get("used_gb", 0.0))
            total = float(item.get("total_gb", 0.0))
            percent = float(item.get("percent", 0.0))

            total_used += used
            total_size += total
            lines.append(f"{device} ({mountpoint}): {used:.1f}/{total:.1f} GB ({percent:.0f}%)")

        overall_percent = (total_used / total_size * 100.0) if total_size > 0 else 0.0
        self.summary_label.setText(
            f"Total used: {total_used:.1f} GB / {total_size:.1f} GB ({overall_percent:.1f}%)"
        )
        self.total_progress.setValue(max(0, min(100, int(round(overall_percent)))))
        self.devices_label.setText("\n".join(lines) if lines else "--")
