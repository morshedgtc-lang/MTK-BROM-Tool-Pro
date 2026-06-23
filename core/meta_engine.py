import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "mtkclient"))

from core.logger import log
from mtkclient.Library.meta import META
from mtkclient.Library.mtk_crypto import (
    decode_imei, encode_imei,
    calc_checksum, is_luhn_valid, make_luhn_checksum,
    decrypt_cssd, create_cssd,
)
from mtkclient.Library.utils import find_binary


class MetaEngine:
    def __init__(self, mtk=None):
        self._mtk = mtk
        self._meta = None

    def set_connection(self, mtk):
        self._mtk = mtk
        if mtk:
            self._meta = META(mtk, loglevel=30)

    @property
    def connected(self) -> bool:
        return self._mtk is not None

    def enter_meta_mode(self, timeout: int = 30) -> bool:
        if not self._meta:
            log.error("META", "No connection")
            return False
        try:
            log.info("META", "Attempting META mode entry (reconnect device)...")
            result = self._meta.init(metamode=META.Mode.EMETA.value, maxtries=timeout)
            if result:
                log.info("META", "META mode entered successfully")
            else:
                log.error("META", "META mode entry failed")
            return result
        except Exception as e:
            log.error("META", f"META init error: {e}")
            return False

    def enter_meta_wdg(self) -> bool:
        if not self._meta:
            return False
        try:
            log.info("META", "Entering META mode via watchdog...")
            return self._meta.init_wdg()
        except Exception as e:
            log.error("META", f"META WDG error: {e}")
            return False

    def set_boot_mode(self, porttype: str) -> bool:
        if not self._mtk:
            return False
        try:
            return self._mtk.daloader.setmetamode(porttype)
        except Exception as e:
            log.error("META", f"Set boot mode error: {e}")
            return False

    def read_imeis(self, aeskey: str = "00000000000000000000000000000000",
                   seed: str = "00000000000000000000000000000000") -> list:
        if not self._mtk or not hasattr(self._mtk, "daloader") or not self._mtk.daloader:
            log.error("IMEI", "No connection / DA not loaded")
            return []

        try:
            from mtkclient.Library.DA.mtk_da_handler import DaHandler
            dh = DaHandler(self._mtk, loglevel=30)

            nvdata = dh.da_read_partition(partitionname="nvdata")
            if not nvdata:
                log.error("IMEI", "Failed to read nvdata partition")
                return []

            aeskey_bytes = bytes.fromhex(aeskey)
            seed_bytes = bytes.fromhex(seed) if isinstance(seed, str) else seed

            otp = self._mtk.config.get_otp() if hasattr(self._mtk.config, "get_otp") else None

            imeis = []
            pos = 0
            while True:
                pos = nvdata.find(b"\x4C\x44\x49\x00\x10\xEF\x0A\x00\x0A", pos)
                if pos == -1:
                    break
                nvitem_data = nvdata[pos:pos + 0x180]
                result = self._mtk.daloader.nvitem(
                    data=nvitem_data, encrypt=False,
                    otp=otp, seed=seed_bytes,
                    aeskey=aeskey_bytes, display=False
                )
                for i in range(len(result) // 0x20):
                    entry = bytearray(result[i * 0x20:i * 0x20 + 0x20])
                    if entry[:0xA] == b"\xFF" * 0xA:
                        continue
                    csum = calc_checksum(entry, 0xA)
                    if csum == entry[0xA:0xA + 8]:
                        imei = decode_imei(entry[:0xA])
                        imeis.append(imei)
                        log.info("IMEI", f"IMEI{i + 1}: {imei} "
                                         f"({'valid' if is_luhn_valid(imei) else 'INVALID'})")
                pos += 1

            return imeis

        except Exception as e:
            log.error("IMEI", f"Read IMEI error: {e}")
            return []

    def write_imeis(self, imeis: list,
                    aeskey: str = "00000000000000000000000000000000",
                    seed: str = "00000000000000000000000000000000") -> bool:
        if not self._mtk or not hasattr(self._mtk, "daloader"):
            return False

        try:
            from mtkclient.Library.DA.mtk_da_handler import DaHandler
            dh = DaHandler(self._mtk, loglevel=30)

            for i in range(len(imeis)):
                pre = imeis[i][:14] + "0"
                imeis[i] = pre[:14] + str(make_luhn_checksum(pre))

            nvdata = dh.da_read_partition(partitionname="nvdata")
            if not nvdata:
                return False

            aeskey_bytes = bytes.fromhex(aeskey)
            seed_bytes = bytes.fromhex(seed) if isinstance(seed, str) else seed
            otp = self._mtk.config.get_otp() if hasattr(self._mtk.config, "get_otp") else None

            pos = -1
            while True:
                pos = nvdata.find(b"\x4C\x44\x49\x00\x10\xEF\x0A\x00\x0A", pos + 1)
                if pos == -1:
                    break

                old_data = nvdata[pos:pos + 0x180]
                nvitem_data = bytearray()
                for imei in imeis:
                    enc = encode_imei(imei) + b"\x00\x00"
                    csum = calc_checksum(enc, 0xA)
                    nvitem_data.extend(enc + csum + b"\x00" * 0xE)

                for _ in range(10 - len(imeis)):
                    dummy = b"\xFF" * 0xA
                    csum = calc_checksum(dummy, 0xA)
                    nvitem_data.extend(dummy + csum + b"\x00" * 0xE)

                header = old_data[:0x40]
                result = self._mtk.daloader.nvitem(
                    data=header + nvitem_data, encrypt=True,
                    otp=otp, seed=seed_bytes,
                    aeskey=aeskey_bytes, display=False
                )
                nvdata = bytearray(nvdata)
                nvdata[pos:pos + 0x180] = header + result

            if dh.da_write_partition(partitionname="nvdata", data=bytes(nvdata)):
                log.info("IMEI", f"IMEIs written: {imeis}")
                return True

            log.error("IMEI", "Failed to write IMEIs")
            return False

        except Exception as e:
            log.error("IMEI", f"Write IMEI error: {e}")
            return False

    def read_nvram_partition(self) -> bytes:
        if not self._mtk:
            return b""
        try:
            from mtkclient.Library.DA.mtk_da_handler import DaHandler
            dh = DaHandler(self._mtk, loglevel=30)
            return dh.da_read_partition(partitionname="nvdata")
        except Exception as e:
            log.error("NVRAM", f"Read NVRAM error: {e}")
            return b""
