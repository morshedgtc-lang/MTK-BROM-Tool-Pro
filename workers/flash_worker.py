import os
from PySide6.QtCore import QThread, Signal
from core.flash_engine import FlashEngine, parse_scatter
from core.logger import log


class FlashWorker(QThread):
    progress = Signal(int, str)
    partition_done = Signal(str, bool)
    finished = Signal(bool, str)
    error = Signal(str)

    def __init__(self, mtk, da_handler, scatter_path: str = "",
                 directory: str = "", partitions: list = None, parent=None):
        super().__init__(parent)
        self._mtk = mtk
        self._da_handler = da_handler
        self._scatter_path = scatter_path
        self._directory = directory
        self._partitions = partitions or []
        self._engine = FlashEngine(mtk, da_handler)

    def run(self):
        try:
            resolve_list = []

            if self._scatter_path and os.path.exists(self._scatter_path):
                self.progress.emit(0, f"Loading scatter: {os.path.basename(self._scatter_path)}")
                resolved = parse_scatter(self._scatter_path)
                if self._partitions:
                    names = {p.lower() for p in self._partitions}
                    resolved = [p for p in resolved if p["name"].lower() in names]
                resolve_list = resolved
                base_dir = os.path.dirname(self._scatter_path) if not self._directory else self._directory
            elif self._partitions:
                base_dir = self._directory or ""
                resolve_list = [{"name": n, "file_name": f"{n}.img", "size": 0, "start": 0}
                                for n in self._partitions]
            else:
                self.error.emit("No partitions or scatter file provided")
                self.finished.emit(False, "Nothing to flash")
                return

            total = len(resolve_list)
            done = 0

            for idx, part in enumerate(resolve_list):
                name = part["name"]
                file_name = part.get("file_name", f"{name}.img")
                file_path = os.path.join(base_dir, file_name)

                if not os.path.exists(file_path):
                    log.warn("FLASH", f"File not found: {file_path}")
                    self.partition_done.emit(name, False)
                    done += 1
                    continue

                with open(file_path, "rb") as f:
                    data = f.read()

                pct = int((done / total) * 100)
                self.progress.emit(pct, f"Writing {name} ({done + 1}/{total})...")

                ok = self._engine.write_partition(name, data)
                self.partition_done.emit(name, ok)
                done += 1

            found = sum(1 for p in resolve_list
                        if os.path.exists(os.path.join(base_dir, p.get("file_name", p["name"] + ".img"))))
            self.progress.emit(100, f"Done: {found}/{total}")
            self.finished.emit(True, f"{done}/{total} partitions flashed")

        except Exception as e:
            log.error("FLASH", f"Flash error: {e}")
            self.error.emit(str(e))
            self.finished.emit(False, str(e))
