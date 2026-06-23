import os
import re
from core.logger import log


def parse_scatter(path: str) -> list:
    partitions = []
    current = {}
    in_general = False
    in_partition = False

    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            stripped = line.strip()

            if stripped.startswith("- general:"):
                in_general = True
                in_partition = False
                continue

            if stripped.startswith("- partition_index:"):
                if current:
                    partitions.append(current)
                current = {"index": stripped.split(":")[-1].strip()}
                in_general = False
                in_partition = True
                continue

            if ":" in stripped and not stripped.startswith("#"):
                key, _, val = stripped.partition(":")
                key = key.strip()
                val = val.strip()
                if in_partition:
                    current[key] = val
                elif in_general and key == "  info" and ":" in val:
                    gk, _, gv = val.partition(":")
                    current[gk.strip()] = gv.strip()

    if current:
        partitions.append(current)

    resolved = []
    for p in partitions:
        name = p.get("partition_name", "")
        file_name = p.get("file_name", f"{name}.bin")
        size_str = p.get("partition_size", "0")
        start_str = p.get("linear_start_addr", "0")
        try:
            size = int(size_str, 16) if size_str.startswith("0x") else int(size_str)
        except ValueError:
            size = 0
        try:
            start = int(start_str, 16) if start_str.startswith("0x") else int(start_str)
        except ValueError:
            start = 0
        resolved.append({
            "name": name,
            "file_name": file_name,
            "size": size,
            "start": start,
            "is_download": p.get("is_download", "true").lower() == "true",
        })

    log.info("SCATTER", f"Parsed {len(resolved)} partitions from {path}")
    return resolved


class FlashEngine:
    def __init__(self, mtk=None, da_handler=None):
        self._mtk = mtk
        self._da_handler = da_handler

    def set_connection(self, mtk, da_handler):
        self._mtk = mtk
        self._da_handler = da_handler

    @property
    def connected(self) -> bool:
        return self._mtk is not None and self._da_handler is not None

    def write_partition(self, name: str, data: bytes, progress_cb=None) -> bool:
        if not self.connected:
            log.error("FLASH", "Not connected")
            return False

        try:
            if progress_cb:
                progress_cb(0, f"Writing {name}...")

            result = self._da_handler.da_write_partition(partitionname=name, data=data)

            if progress_cb:
                progress_cb(100, f"Done: {name}")

            if result is True:
                log.info("FLASH", f"Wrote {name}: {len(data)} bytes OK")
                return True

            log.error("FLASH", f"Write {name} failed")
            return False

        except Exception as e:
            log.error("FLASH", f"Write {name} error: {e}")
            return False

    def write_partitions_from_dir(self, directory: str, partitions: list, progress_cb=None) -> dict:
        results = {}
        total = len(partitions)

        for idx, part in enumerate(partitions):
            name = part.get("name", "")
            file_name = part.get("file_name", f"{name}.bin")
            file_path = os.path.join(directory, file_name)

            if not os.path.exists(file_path):
                log.warn("FLASH", f"File not found: {file_path}, skipping {name}")
                results[name] = False
                continue

            with open(file_path, "rb") as f:
                data = f.read()

            if progress_cb:
                pct = int((idx / total) * 100)
                progress_cb(pct, f"Writing {name} ({idx + 1}/{total})...")

            ok = self.write_partition(name, data)
            results[name] = ok

        if progress_cb:
            progress_cb(100, f"Done: {sum(1 for v in results.values() if v)}/{total} OK")

        return results
