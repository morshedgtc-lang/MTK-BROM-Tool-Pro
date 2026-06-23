from PySide6.QtWidgets import (QMainWindow, QTabWidget, QWidget, QVBoxLayout,
                               QLabel, QStatusBar)
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont

from ui.device_panel import DevicePanel
from ui.partition_panel import PartitionPanel
from ui.action_panel import ActionPanel
from ui.flash_panel import FlashPanel
from ui.format_panel import FormatPanel
from ui.meta_panel import MetaPanel
from ui.log_panel import LogPanel
from core.logger import log


class MainWindow(QMainWindow):
    APP_NAME = "MTK BROM Tool v2.0 — Service Edition"
    APP_TITLE = "MTK BROM Tool v2.0 — Service Edition"

    def __init__(self):
        super().__init__()
        self._connection = {"mtk": None, "da_handler": None}
        self._build_ui()

    def _build_ui(self):
        self.setWindowTitle(self.APP_TITLE)
        self.setMinimumSize(950, 720)
        self.resize(1200, 820)

        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(8)

        header = QLabel(self.APP_NAME)
        header.setStyleSheet("font-size: 22px; font-weight: 700; color: #e6edf3; "
                             "padding: 4px 0 8px 0;")
        layout.addWidget(header)

        self._tabs = QTabWidget()
        self._tabs.setTabPosition(QTabWidget.North)

        # Device tab
        self._device_panel = DevicePanel()
        self._device_panel.connection_ready.connect(self._on_connection_ready)
        self._tabs.addTab(self._device_panel, "🔌  Device")

        # Partition viewer tab
        self._partition_panel = PartitionPanel()
        self._tabs.addTab(self._partition_panel, "💾  Partitions")

        # Backup tab
        self._action_panel = ActionPanel()
        self._tabs.addTab(self._action_panel, "📥  Backup")

        # Flash tab
        self._flash_panel = FlashPanel(mtk_provider=lambda: self._connection)
        self._tabs.addTab(self._flash_panel, "⚡  Flash")

        # Format tab
        self._format_panel = FormatPanel(mtk_provider=lambda: self._connection)
        self._tabs.addTab(self._format_panel, "🗑  Format")

        # META tab
        self._meta_panel = MetaPanel(mtk_provider=lambda: self._connection)
        self._tabs.addTab(self._meta_panel, "🛠  META / IMEI")

        # Log tab
        self._log_panel = LogPanel()
        self._tabs.addTab(self._log_panel, "📋  Log")

        layout.addWidget(self._tabs)

        self._status_bar = QStatusBar()
        self._status_bar.showMessage("Ready — scan and connect a device first")
        self.setStatusBar(self._status_bar)

    def _on_connection_ready(self, mtk, da_handler):
        self._connection["mtk"] = mtk
        self._connection["da_handler"] = da_handler

        chip = getattr(mtk.config, "chipname", getattr(mtk.config, "chip_name", "?"))
        self._status_bar.showMessage(f"Connected: {chip} — all tabs active")

        gpt = self._partition_panel
        try:
            parts = mtk.daloader.get_partition_data()
            entries = []
            for p in parts:
                pagesize = getattr(mtk.config, "pagesize", 512)
                entries.append({
                    "name": getattr(p, "name", "?"),
                    "size": getattr(p, "sectors", 0) * pagesize,
                    "region": "user",
                    "type": "GPT",
                })
            gpt.set_partitions(entries)
            self._tabs.setCurrentIndex(1)
            log.info("UI", f"Populated {len(entries)} partitions from device")
        except Exception as e:
            log.warn("UI", f"Partition load: {e}")
