import serial.tools.list_ports
from core.logger import log


class DeviceInfo:
    def __init__(self):
        self.com_port: str = ""
        self.chip_name: str = ""
        self.hw_code: int = 0
        self.hw_sub_code: int = 0
        self.hw_version: int = 0
        self.brom_detected: bool = False
        self.preloader_detected: bool = False
        self.da_mode: bool = False
        self.security: str = ""
        self.sla_enabled: bool = False
        self.daa_enabled: bool = False
        self.soc_id: str = ""


def scan_com_ports() -> list:
    results = []
    for p in serial.tools.list_ports.comports():
        vid = p.vid or 0
        pid = p.pid or 0
        is_mtk = (
            vid == 0x0E8D
            or "mediatek" in p.description.lower()
            or "preloader" in p.description.lower()
            or "mtk" in p.description.lower()
            or "brom" in p.description.lower()
        )
        if is_mtk:
            info = DeviceInfo()
            info.com_port = p.device
            info.brom_detected = True
            info.preloader_detected = "preloader" in p.description.lower()
            log.info("USB", f"MTK on {p.device}: {p.description} (VID=0x{vid:04X} PID=0x{pid:04X})")
            results.append(info)
    return results
