from PySide6.QtCore import QThread, Signal
from core.meta_engine import MetaEngine
from core.logger import log


class MetaWorker(QThread):
    progress = Signal(int, str)
    imei_read = Signal(list)
    finished = Signal(bool, str)
    error = Signal(str)

    def __init__(self, mtk, operation: str = "read_imei",
                 imeis: list = None,
                 aeskey: str = "00000000000000000000000000000000",
                 seed: str = "00000000000000000000000000000000",
                 parent=None):
        super().__init__(parent)
        self._mtk = mtk
        self._operation = operation
        self._imeis = imeis or []
        self._aeskey = aeskey
        self._seed = seed
        self._engine = MetaEngine(mtk)

    def run(self):
        try:
            if self._operation == "read_imei":
                self.progress.emit(10, "Reading nvdata partition...")
                imeis = self._engine.read_imeis(aeskey=self._aeskey, seed=self._seed)
                self.imei_read.emit(imeis)
                self.progress.emit(100, f"Found {len(imeis)} IMEI(s)")
                self.finished.emit(True, f"Read {len(imeis)} IMEI(s)")

            elif self._operation == "write_imei":
                self.progress.emit(10, "Writing IMEIs...")
                ok = self._engine.write_imeis(self._imeis, aeskey=self._aeskey, seed=self._seed)
                if ok:
                    self.progress.emit(100, "IMEIs written OK")
                else:
                    self.progress.emit(100, "IMEI write failed")
                self.finished.emit(ok, "IMEI write OK" if ok else "IMEI write failed")

            elif self._operation == "enter_meta":
                self.progress.emit(10, "Entering META mode...")
                ok = self._engine.enter_meta_mode(timeout=30)
                self.progress.emit(100, "META mode OK" if ok else "META mode failed")
                self.finished.emit(ok, "META mode entered" if ok else "META mode failed")

            else:
                self.error.emit(f"Unknown operation: {self._operation}")
                self.finished.emit(False, f"Unknown operation: {self._operation}")

        except Exception as e:
            log.error("META", f"MetaWorker error: {e}")
            self.error.emit(str(e))
            self.finished.emit(False, str(e))
