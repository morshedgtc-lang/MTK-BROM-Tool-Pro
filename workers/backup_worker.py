import os
import hashlib
import json
import threading

from PySide6.QtCore import QThread, Signal

from core.brom_engine import BromEngine
from core.partition_manager import to_scatter, to_manifest, format_size
from core.logger import log


class BackupWorker(QThread):
    progress = Signal(int, str)
    partition_done = Signal(str, bool, int)
    finished = Signal(bool, str)
    error = Signal(str)

    def __init__(self, partitions: list, output_dir: str,
                 generate_scatter: bool = True,
                 generate_manifest: bool = True,
                 verify_sha256: bool = True,
                 parent=None):
        super().__init__(parent)
        self._partitions = partitions
        self._output_dir = output_dir
        self._gen_scatter = generate_scatter
        self._gen_manifest = generate_manifest
        self._verify = verify_sha256
        self._engine = BromEngine()
        self._cancel = threading.Event()

    def cancel(self):
        self._cancel.set()

    def run(self):
        try:
            os.makedirs(self._output_dir, exist_ok=True)
            log.info("BACKUP", f"Output dir: {self._output_dir}")

            self.progress.emit(0, "Connecting to BROM device...")
            config = self._engine.connect()
            if not config:
                self.error.emit("Failed to connect to BROM device")
                self.finished.emit(False, "Connection failed")
                return

            chip_name = config.get("chip_name", "Unknown")
            self.progress.emit(5, f"Connected: {chip_name}")

            self.progress.emit(10, "Loading Download Agent...")
            if not self._engine.load_da(chip_name):
                self.error.emit("Failed to load DA")
                self.finished.emit(False, "DA load failed")
                return

            self.progress.emit(15, "DA loaded, reading partitions...")
            gpt_parts = self._engine.read_gpt()
            total = len(self._partitions)
            completed = 0

            backed_up = []

            for part_name in self._partitions:
                if self._cancel.is_set():
                    log.warn("BACKUP", "Cancelled by user")
                    break

                pct_base = 15 + (completed / total) * 75 if total > 0 else 15
                self.progress.emit(int(pct_base), f"Dumping {part_name}...")

                data = self._engine.read_flash_by_name(
                    part_name,
                    callback=lambda p, s: self.progress.emit(
                        int(pct_base + (p * 0.75 / total)), s
                    )
                )

                if not data:
                    log.warn("BACKUP", f"{part_name}: no data read, skipping")
                    self.partition_done.emit(part_name, False, 0)
                    completed += 1
                    continue

                output_path = os.path.join(self._output_dir, f"{part_name}.img")
                with open(output_path, "wb") as f:
                    f.write(data)

                sha = ""
                if self._verify:
                    sha = hashlib.sha256(data).hexdigest()
                    log.info("BACKUP", f"{part_name}: SHA256={sha[:16]}...")

                file_size = len(data)
                backed_up.append({
                    "name": part_name,
                    "size": file_size,
                    "sha256": sha,
                })

                self.partition_done.emit(part_name, True, file_size)
                log.info("BACKUP", f"{part_name}: {format_size(file_size)}")
                completed += 1

            if self._gen_scatter and backed_up:
                scatter_content = to_scatter(backed_up)
                scatter_path = os.path.join(self._output_dir, "scatter.txt")
                with open(scatter_path, "w") as f:
                    f.write(scatter_content)
                log.info("BACKUP", f"Scatter saved: scatter.txt")

            if self._gen_manifest:
                manifest = to_manifest(backed_up, chip_name=chip_name)
                manifest_path = os.path.join(self._output_dir, "manifest.json")
                with open(manifest_path, "w") as f:
                    json.dump(manifest, f, indent=2)
                log.info("BACKUP", f"Manifest saved: manifest.json")

            self.progress.emit(100, f"Done: {completed}/{total} partitions")
            log.info("BACKUP", f"Complete: {completed}/{total} partitions -> {self._output_dir}")
            self.finished.emit(True, f"{completed}/{total} partitions backed up")

        except Exception as e:
            log.error("BACKUP", f"Backup error: {e}")
            self.error.emit(str(e))
            self.finished.emit(False, str(e))
        finally:
            try:
                self._engine.disconnect()
            except Exception:
                pass
