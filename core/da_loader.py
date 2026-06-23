import os
from core.logger import log

MTKCLIENT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "..", "mtkclient")

DA_MAP = {
    "MT6572": "MTK_AllInOne_DA_7687.bin",
    "MT6580": "MTK_AllInOne_DA_7687.bin",
    "MT6582": "MTK_AllInOne_DA_7687.bin",
    "MT6592": "MTK_AllInOne_DA_mt6590.bin",
    "MT6595": "MTK_AllInOne_DA_mt6590.bin",
    "MT6735": "MTK_AllInOne_DA_7687.bin",
    "MT6737": "MTK_AllInOne_DA_7687.bin",
    "MT6739": "MTK_AllInOne_DA_7687.bin",
    "MT6750": "MTK_AllInOne_DA_7687.bin",
    "MT6753": "MTK_AllInOne_DA_7687.bin",
    "MT6755": "MTK_AllInOne_DA_7687.bin",
    "MT6757": "MTK_AllInOne_DA_2625.bin",
    "MT6761": "MTK_AllInOne_DA_2625.bin",
    "MT6762": "MTK_AllInOne_DA_2625.bin",
    "MT6763": "MTK_AllInOne_DA_2625.bin",
    "MT6765": "MTK_AllInOne_DA_2625.bin",
    "MT6768": "MTK_AllInOne_DA_2625.bin",
    "MT6771": "MTK_AllInOne_DA_2625.bin",
    "MT6779": "MTK_AllInOne_DA_2625.bin",
    "MT6781": "MTK_AllInOne_DA_2625.bin",
    "MT6785": "MTK_AllInOne_DA_2625.bin",
    "MT6789": "MTK_AllInOne_DA_2625.bin",
    "MT6833": "MTK_AllInOne_DA_2625.bin",
    "MT6835": "MTK_AllInOne_DA_2625.bin",
    "MT6853": "MTK_AllInOne_DA_2625.bin",
    "MT6855": "MTK_AllInOne_DA_2625.bin",
    "MT6877": "MTK_AllInOne_DA_2625.bin",
    "MT6886": "MTK_AllInOne_DA_2625.bin",
    "MT6891": "MTK_AllInOne_DA_2625.bin",
    "MT6893": "MTK_AllInOne_DA_2625.bin",
    "MT6895": "MTK_AllInOne_DA_2625.bin",
    "MT6983": "MTK_AllInOne_DA_2625.bin",
    "MT6985": "MTK_AllInOne_DA_2625.bin",
}


def get_da_path(chip_name: str = "") -> str:
    da_dir = os.path.join(MTKCLIENT_DIR, "mtkclient", "Loader")

    if chip_name:
        for key, da_file in DA_MAP.items():
            if key in chip_name.upper():
                path = os.path.join(da_dir, da_file)
                if os.path.exists(path):
                    log.info("DA", f"Selected DA for {chip_name}: {da_file}")
                    return path

    fallback = os.path.join(da_dir, "MTK_AllInOne_DA_2625.bin")
    if os.path.exists(fallback):
        log.info("DA", f"Using default DA: MTK_AllInOne_DA_2625.bin")
        return fallback

    alt = os.path.join(da_dir, "MTK_DA_V5.bin")
    if os.path.exists(alt):
        log.info("DA", f"Using fallback DA: MTK_DA_V5.bin")
        return alt

    log.error("DA", "No DA file found in mtkclient Loader directory")
    return ""


def get_available_da_list() -> list:
    da_dir = os.path.join(MTKCLIENT_DIR, "mtkclient", "Loader")
    if not os.path.isdir(da_dir):
        return []
    return sorted([f for f in os.listdir(da_dir) if f.endswith(".bin") and f != "Preloader"])
