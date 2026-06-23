from PySide6.QtCore import QThread, Signal

from core.usb_detector import scan_com_ports
from core.logger import log


class ScanWorker(QThread):
    finished = Signal(object)
    error = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._timeout = 3.0

    def set_timeout(self, t: float):
        self._timeout = t

    def run(self):
        try:
            log.info("SCAN", "Scanning for MTK devices...")
            devices = scan_com_ports()
            if not devices:
                log.warn("SCAN", "No MTK devices found")
            else:
                log.info("SCAN", f"Found {len(devices)} MTK device(s)")
            self.finished.emit(devices)
        except Exception as e:
            log.error("SCAN", f"Scan error: {e}")
            self.error.emit(str(e))
