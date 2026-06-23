from core.logger import log


class FormatEngine:
    FRP_PARTITIONS = [
        "frp",
        "protect1",
        "protect2",
        "secro",
        "seccfg",
    ]

    SAFE_LIST = [
        "userdata",
        "cache",
    ]

    DANGER_LIST = [
        "nvram", "nvdata", "persist",
        "boot", "system", "vendor",
        "tee1", "tee2",
    ]

    def __init__(self, mtk=None, da_handler=None):
        self._mtk = mtk
        self._da_handler = da_handler

    def set_connection(self, mtk, da_handler):
        self._mtk = mtk
        self._da_handler = da_handler

    @property
    def connected(self) -> bool:
        return self._mtk is not None and self._da_handler is not None

    def _get_partition_addr_len(self, name: str) -> tuple:
        if not self._mtk or not self._da_handler:
            return 0, 0
        try:
            gpt = self._mtk.daloader.get_partition_data()
            for p in gpt:
                if hasattr(p, "name") and p.name.lower() == name.lower():
                    pagesize = getattr(self._mtk.config, "pagesize", 512)
                    addr = p.sector * pagesize
                    length = p.sectors * pagesize
                    return addr, length
        except Exception:
            pass
        return 0, 0

    def format_partition(self, name: str, progress_cb=None) -> bool:
        if not self.connected:
            log.error("FORMAT", "Not connected")
            return False

        try:
            addr, length = self._get_partition_addr_len(name)
            if addr == 0 or length == 0:
                log.error("FORMAT", f"Partition {name} not found in GPT")
                return False

            if progress_cb:
                progress_cb(10, f"Formatting {name}...")

            log.info("FORMAT", f"Erasing {name} at 0x{addr:X}, length=0x{length:X}")
            result = self._mtk.daloader.formatflash(
                addr=addr, length=length,
                partitionname=name, parttype="user",
                display=False
            )

            if progress_cb:
                progress_cb(100, f"Done: {name}")

            if result:
                log.info("FORMAT", f"Formatted {name} OK")
            else:
                log.error("FORMAT", f"Format {name} failed")

            return bool(result)

        except Exception as e:
            log.error("FORMAT", f"Format {name} error: {e}")
            return False

    def wipe_frp(self, progress_cb=None) -> dict:
        results = {}
        for name in self.FRP_PARTITIONS:
            ok = self.format_partition(name, progress_cb)
            results[name] = ok
        return results

    def safe_format(self, names: list, progress_cb=None) -> dict:
        results = {}
        for name in names:
            if name.lower() not in [s.lower() for s in self.SAFE_LIST]:
                log.warn("FORMAT", f"{name} is not in safe list, skipping")
                continue
            ok = self.format_partition(name, progress_cb)
            results[name] = ok
        return results

    def format_by_names(self, names: list, progress_cb=None) -> dict:
        results = {}
        total = len(names)
        for idx, name in enumerate(names):
            if progress_cb:
                pct = int((idx / total) * 100)
                progress_cb(pct, f"Formatting {name} ({idx + 1}/{total})...")
            ok = self.format_partition(name)
            results[name] = ok
        if progress_cb:
            progress_cb(100, f"Done: {sum(1 for v in results.values() if v)}/{total}")
        return results

    def write_zeros(self, name: str, progress_cb=None) -> bool:
        if not self.connected:
            return False

        try:
            addr, length = self._get_partition_addr_len(name)
            if addr == 0 or length == 0:
                return False

            log.warn("FORMAT", f"Zero-filling {name}: {length} bytes")
            zero_data = b"\x00" * min(length, 1024 * 1024)
            written = 0
            chunk_size = len(zero_data)

            while written < length:
                if progress_cb:
                    progress_cb(int((written / length) * 100), f"Zero-filling {name}...")

                remaining = length - written
                chunk = zero_data[:min(chunk_size, remaining)]

                ok = self._mtk.daloader.writeflash(
                    addr=addr + written, length=len(chunk),
                    parttype="user", wdata=chunk, display=False
                )
                if not ok:
                    log.error("FORMAT", f"Zero-fill failed at offset 0x{written:X}")
                    return False

                written += len(chunk)

            if progress_cb:
                progress_cb(100, f"Zero-filled {name} OK")
            return True

        except Exception as e:
            log.error("FORMAT", f"Zero-fill {name} error: {e}")
            return False
