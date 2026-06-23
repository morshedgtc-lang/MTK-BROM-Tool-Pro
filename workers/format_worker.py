from PySide6.QtCore import QThread, Signal
from core.format_engine import FormatEngine
from core.logger import log


class FormatWorker(QThread):
    progress = Signal(int, str)
    partition_done = Signal(str, bool)
    finished = Signal(bool, str)
    error = Signal(str)

    def __init__(self, mtk, da_handler, partitions: list,
                 mode: str = "format", parent=None):
        super().__init__(parent)
        self._mtk = mtk
        self._da_handler = da_handler
        self._partitions = partitions
        self._mode = mode
        self._engine = FormatEngine(mtk, da_handler)

    def run(self):
        try:
            total = len(self._partitions)
            done = 0

            for idx, name in enumerate(self._partitions):
                pct = int((done / total) * 100)
                self.progress.emit(pct, f"{self._mode.title()} {name} ({done+1}/{total})...")

                if self._mode == "format":
                    ok = self._engine.format_partition(name)
                elif self._mode == "zero":
                    ok = self._engine.write_zeros(name)
                elif self._mode == "frp":
                    ok = self._engine.wipe_frp().get(name, False)
                else:
                    ok = False

                self.partition_done.emit(name, ok)
                done += 1

            self.progress.emit(100, f"Done: {done}/{total}")
            self.finished.emit(True, f"{done}/{total} partitions {self._mode}ed")

        except Exception as e:
            log.error("FORMAT", f"Format error: {e}")
            self.error.emit(str(e))
            self.finished.emit(False, str(e))
