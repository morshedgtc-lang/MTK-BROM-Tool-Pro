import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "mtkclient"))

from core.logger import log
from core.da_loader import get_da_path

from mtkclient.config.mtk_config import MtkConfig
from mtkclient.Library.mtk_class import Mtk
from mtkclient.Library.DA.mtk_da_handler import DaHandler


class BromEngine:
    def __init__(self):
        self._mtk = None
        self._da_handler = None
        self._connected = False
        self._da_loaded = False
        self._config = {}
        self._last_error = ""
        self._pagesize = 512

    @property
    def connected(self) -> bool:
        return self._connected

    @property
    def da_loaded(self) -> bool:
        return self._da_loaded

    @property
    def chip_config(self) -> dict:
        return dict(self._config)

    @property
    def last_error(self) -> str:
        return self._last_error

    def connect(self, port: str = "") -> dict:
        try:
            cfg = MtkConfig(loglevel=30, gui=None, guiprogress=None)
            if port:
                cfg.vid = 0x0E8D
                cfg.pid = -1
                cfg.interface = -1

            mtk = Mtk(config=cfg, loglevel=30, serialportname=port if port else None)

            da_handler = DaHandler(mtk, loglevel=30)
            mtk = da_handler.connect(mtk, directory=".")
            if mtk is None:
                self._last_error = "Failed to connect — device not in BROM/preloader mode"
                log.error("BROM", self._last_error)
                return {}

            self._mtk = mtk
            self._da_handler = da_handler
            self._connected = True

            self._config = {
                "hw_code": getattr(mtk.config, "hwcode", 0),
                "hw_sub_code": getattr(mtk.config, "hwsubcode", 0),
                "hw_version": getattr(mtk.config, "hwversion", 0),
                "chip_name": getattr(mtk.config, "chipname", getattr(mtk.config, "chip_name", "")),
                "sbc": bool(mtk.config.target_config.get("sbc", False)) if mtk.config.target_config else False,
                "daa": bool(mtk.config.target_config.get("daa", False)) if mtk.config.target_config else False,
                "sla": bool(mtk.config.target_config.get("sla", False)) if mtk.config.target_config else False,
                "is_brom": bool(mtk.config.is_brom),
            }

            pagesize = getattr(mtk.config, "pagesize", 512)
            if pagesize:
                self._pagesize = pagesize

            log.info("BROM", f"Connected: chip={self._config.get('chip_name','?')} "
                            f"hw=0x{self._config.get('hw_code',0):X} "
                            f"pagesize={self._pagesize}")
            return self._config

        except Exception as e:
            self._last_error = str(e)
            log.error("BROM", f"Connect failed: {e}")
            return {}

    def load_da(self, chip_name: str = "") -> bool:
        if not self._connected or not self._mtk:
            self._last_error = "Not connected"
            return False

        try:
            da_path = get_da_path(chip_name)
            if da_path:
                log.info("DA", f"Using DA: {da_path}")
                self._mtk.config.loader = da_path

            if self._da_handler:
                mtk = self._da_handler.configure_da(self._mtk)
                if mtk is None:
                    self._last_error = "DA configuration failed"
                    log.error("DA", self._last_error)
                    return False
                self._mtk = mtk
                self._da_loaded = True
                log.info("DA", "DA uploaded successfully")
                return True

            self._last_error = "DA handler not initialized"
            return False

        except Exception as e:
            self._last_error = str(e)
            log.error("DA", f"DA load failed: {e}")
            return False

    def read_gpt(self) -> list:
        if not self._connected or not self._mtk:
            self._last_error = "Not connected"
            return []

        try:
            partitions = self._mtk.daloader.get_partition_data()
            if not partitions or (isinstance(partitions, list) and len(partitions) == 0):
                log.warn("GPT", "No partitions found")
                return []
            if isinstance(partitions, list) and len(partitions) == 2 and partitions[0] is False:
                log.warn("GPT", "Failed to read GPT (legacy PMT mode?)")
                return []

            result = []
            for p in partitions:
                name = getattr(p, "name", str(p))
                sector = getattr(p, "sector", 0)
                sectors = getattr(p, "sectors", 0)
                size = sectors * self._pagesize
                result.append({
                    "name": name,
                    "size": size,
                    "start": sector * self._pagesize,
                    "sectors": sectors,
                    "region": "user",
                })

            log.info("GPT", f"Read {len(result)} partitions")
            return result

        except Exception as e:
            self._last_error = str(e)
            log.error("GPT", f"Read GPT failed: {e}")
            return []

    def read_flash(self, partition_name: str, callback=None) -> bytes:
        if not self._connected or not self._da_handler:
            self._last_error = "Not connected"
            return b""

        try:
            log.info("FLASH", f"Reading partition: {partition_name}")

            def progress_cb(current, total):
                if callback:
                    pct = int((current / total) * 100) if total > 0 else 0
                    callback(pct, f"Reading {partition_name}...")

            data = self._da_handler.da_read_partition(partitionname=partition_name)
            if data:
                log.info("FLASH", f"Read {partition_name}: {len(data)} bytes")
            else:
                log.warn("FLASH", f"{partition_name}: empty or not found")
            return data if data else b""

        except Exception as e:
            self._last_error = str(e)
            log.error("FLASH", f"Read {partition_name} failed: {e}")
            return b""

    def read_flash_by_name(self, name: str, callback=None) -> bytes:
        return self.read_flash(name, callback)

    def disconnect(self):
        try:
            if self._mtk and hasattr(self._mtk, "port"):
                self._mtk.port.close()
        except Exception:
            pass
        self._connected = False
        self._da_loaded = False
        self._mtk = None
        self._da_handler = None
        log.info("BROM", "Disconnected")
