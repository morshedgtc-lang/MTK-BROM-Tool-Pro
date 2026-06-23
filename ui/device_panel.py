from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                               QLabel, QGroupBox, QGridLayout, QFrame)
from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QFont

from workers.scan_worker import ScanWorker
from core.logger import log
from core.brom_engine import BromEngine


class DevicePanel(QWidget):
    device_detected = Signal(object)
    connection_ready = Signal(object, object)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._scan_worker = None
        self._brom = None
        self._detected_port = ""
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        header = QHBoxLayout()
        self._status_led = QLabel("●")
        self._status_led.setStyleSheet("color: #555; font-size: 20px;")
        self._status_label = QLabel("Disconnected")
        self._status_label.setStyleSheet("font-size: 14px; font-weight: 600; color: #8b949e;")
        header.addWidget(self._status_led)
        header.addWidget(self._status_label)
        header.addStretch()
        layout.addLayout(header)

        btn_row = QHBoxLayout()
        self._scan_btn = QPushButton("🔍  SCAN BROM DEVICE")
        self._scan_btn.setObjectName("btnScan")
        self._scan_btn.setMinimumHeight(42)
        self._scan_btn.clicked.connect(self._on_scan)
        btn_row.addWidget(self._scan_btn)

        self._connect_btn = QPushButton("CONNECT & LOAD DA")
        self._connect_btn.setObjectName("btnSuccess")
        self._connect_btn.setMinimumHeight(42)
        self._connect_btn.setEnabled(False)
        self._connect_btn.clicked.connect(self._on_connect)
        btn_row.addWidget(self._connect_btn)

        self._disconnect_btn = QPushButton("DISCONNECT")
        self._disconnect_btn.setObjectName("btnSecondary")
        self._disconnect_btn.setMinimumHeight(42)
        self._disconnect_btn.setEnabled(False)
        self._disconnect_btn.clicked.connect(self._on_disconnect)
        btn_row.addWidget(self._disconnect_btn)
        layout.addLayout(btn_row)

        # Chip info group
        info_group = QGroupBox("DEVICE INFO")
        grid = QGridLayout()
        grid.setVerticalSpacing(8)

        self._chip_label = QLabel("--")
        self._chip_label.setStyleSheet("font-weight: 600; font-size: 13px;")
        grid.addWidget(QLabel("Chip:"), 0, 0)
        grid.addWidget(self._chip_label, 0, 1)

        self._hw_label = QLabel("--")
        self._hw_label.setStyleSheet("font-family: Consolas; color: #8b949e;")
        grid.addWidget(QLabel("HW Code:"), 1, 0)
        grid.addWidget(self._hw_label, 1, 1)

        self._com_label = QLabel("--")
        grid.addWidget(QLabel("COM Port:"), 2, 0)
        grid.addWidget(self._com_label, 2, 1)

        self._sec_label = QLabel("--")
        self._sec_label.setStyleSheet("color: #f59e0b;")
        grid.addWidget(QLabel("Security:"), 3, 0)
        grid.addWidget(self._sec_label, 3, 1)

        self._mode_label = QLabel("--")
        grid.addWidget(QLabel("Mode:"), 4, 0)
        grid.addWidget(self._mode_label, 4, 1)

        info_group.setLayout(grid)
        layout.addWidget(info_group)
        layout.addStretch()

        self.set_info(None)

    def _on_scan(self):
        self._scan_btn.setEnabled(False)
        self._scan_btn.setText("⏳  SCANNING...")
        self._status_label.setText("Scanning...")
        self._status_label.setStyleSheet("font-size: 14px; font-weight: 600; color: #f59e0b;")

        self._scan_worker = ScanWorker()
        self._scan_worker.finished.connect(self._on_scan_result)
        self._scan_worker.error.connect(self._on_scan_error)
        self._scan_worker.start()

    def _on_scan_result(self, devices):
        self._scan_btn.setEnabled(True)
        self._scan_btn.setText("🔍  SCAN BROM DEVICE")

        if devices:
            dev = devices[0]
            self._detected_port = dev.com_port
            self._status_label.setText(f"MTK Device on {dev.com_port}")
            self._status_label.setStyleSheet("font-size: 14px; font-weight: 600; color: #22c55e;")
            self._status_led.setStyleSheet("color: #22c55e; font-size: 20px;")
            self._com_label.setText(dev.com_port)
            self._mode_label.setText("Preloader VCOM" if dev.preloader_detected else "BROM Mode")
            self._connect_btn.setEnabled(True)
            self.device_detected.emit(dev)
        else:
            self._status_label.setText("No MTK device found - try manual power-off + connect")
            self._status_label.setStyleSheet("font-size: 14px; font-weight: 600; color: #da3633;")
            self._status_led.setStyleSheet("color: #da3633; font-size: 20px;")
            self._connect_btn.setEnabled(False)

    def _on_scan_error(self, msg):
        self._scan_btn.setEnabled(True)
        self._scan_btn.setText("🔍  SCAN BROM DEVICE")
        self._status_label.setText(f"Scan error: {msg}")

    def _on_connect(self):
        self._connect_btn.setEnabled(False)
        self._connect_btn.setText("CONNECTING...")
        self._status_label.setText("Connecting to BROM...")
        self._status_label.setStyleSheet("font-size: 14px; font-weight: 600; color: #f59e0b;")

        self._brom = BromEngine()
        config = self._brom.connect(port=self._detected_port)
        if not config:
            self._status_label.setText("Connection failed - check device is in BROM/preloader mode")
            self._status_label.setStyleSheet("font-size: 14px; font-weight: 600; color: #da3633;")
            self._connect_btn.setEnabled(True)
            self._connect_btn.setText("CONNECT & LOAD DA")
            return

        self.set_info(config)
        self._status_label.setText("Connected - loading DA...")
        self._com_label.setText(self._detected_port)

        chip = config.get("chip_name", "")

        if not self._brom.load_da(chip):
            self._status_label.setText(f"DA load failed: {self._brom.last_error}")
            self._status_label.setStyleSheet("font-size: 14px; font-weight: 600; color: #da3633;")
            self._connect_btn.setEnabled(True)
            self._connect_btn.setText("CONNECT & LOAD DA")
            return

        self._status_label.setText(f"Connected: {chip}")
        self._status_label.setStyleSheet("font-size: 14px; font-weight: 600; color: #22c55e;")
        self._status_led.setStyleSheet("color: #22c55e; font-size: 20px;")
        self._connect_btn.setText("CONNECTED")
        self._disconnect_btn.setEnabled(True)

        log.info("BROM", f"Connection ready: {chip}")
        self.connection_ready.emit(self._brom._mtk, self._brom._da_handler)

    def _on_disconnect(self):
        if self._brom:
            self._brom.disconnect()
        self._brom = None
        self.reset()

    def set_info(self, config: dict):
        if config:
            self._chip_label.setText(config.get("chip_name", "--"))
            self._hw_label.setText(f"0x{config.get('hw_code', 0):X}")
            sec = config
            self._sec_label.setText(
                f"SLA={'Y' if sec.get('sla') else 'N'}  "
                f"DAA={'Y' if sec.get('daa') else 'N'}  "
                f"SBC={'Y' if sec.get('sbc') else 'N'}"
            )
        else:
            self._chip_label.setText("--")
            self._hw_label.setText("--")
            self._com_label.setText("--")
            self._sec_label.setText("--")
            self._mode_label.setText("--")

    def reset(self):
        self._status_label.setText("Disconnected")
        self._status_label.setStyleSheet("font-size: 14px; font-weight: 600; color: #8b949e;")
        self._status_led.setStyleSheet("color: #555; font-size: 20px;")
        self._connect_btn.setEnabled(False)
        self._connect_btn.setText("CONNECT & LOAD DA")
        self._disconnect_btn.setEnabled(False)
        self.set_info(None)
