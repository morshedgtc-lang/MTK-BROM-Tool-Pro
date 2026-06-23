from core.logger import log


def format_size(size_bytes: int) -> str:
    if size_bytes >= 1073741824:
        return f"{size_bytes / 1073741824:.2f} GB"
    if size_bytes >= 1048576:
        return f"{size_bytes / 1048576:.2f} MB"
    if size_bytes >= 1024:
        return f"{size_bytes / 1024:.2f} KB"
    return f"{size_bytes} B"


def to_scatter(partitions: list) -> str:
    lines = []
    lines.append("# ##########################################################")
    lines.append("#")
    lines.append("#  General Setting")
    lines.append("#")
    lines.append("# ##########################################################")
    lines.append("- general: MTK_PLATFORM_CFG")
    lines.append("  info:")
    lines.append("  - config_version: V1.1.2")
    lines.append("    platform: MT6765")
    lines.append("    storage: EMMC")
    lines.append("    boot_channel: MSDC_0")
    lines.append("    block_size: 0x20000")
    lines.append("# ##########################################################")
    lines.append("#")
    lines.append("#  Layout Setting")
    lines.append("#")
    lines.append("# ##########################################################")

    for i, part in enumerate(partitions):
        name = part.get("name", f"sys{i}")
        size = part.get("size", 0)
        start = part.get("start", 0)
        region = part.get("region", "EMMC_USER")
        is_download = "true"
        ptype = "NORMAL_ROM"
        if any(ext in name.lower() for ext in [".img", "ext4", "f2fs"]):
            ptype = "EXT4_IMG"

        lines.append(f"- partition_index: SYS{i}")
        lines.append(f"  partition_name: {name}")
        lines.append(f"  file_name: {name}.bin")
        lines.append(f"  is_download: {is_download}")
        lines.append(f"  type: {ptype}")
        lines.append(f"  linear_start_addr: 0x{start:X}")
        lines.append(f"  physical_start_addr: 0x{start:X}")
        lines.append(f"  partition_size: 0x{size:X}")
        lines.append(f"  region: {region}")
        lines.append(f"  storage: HW_STORAGE_EMMC")
        lines.append(f"  boundary_check: true")
        lines.append(f"  is_reserved: false")
        lines.append(f"  operation_type: UPDATE")
        lines.append(f"  reserve: 0x00")
        lines.append("")

    return "\n".join(lines)


def to_manifest(partitions: list, chip_name: str = "", serial: str = "") -> dict:
    entries = []
    for p in partitions:
        entries.append({
            "name": p.get("name", ""),
            "size": p.get("size", 0),
            "region": p.get("region", ""),
            "sha256": "",
        })
    return {
        "tool": "MTK_BROM_Tool V1.0",
        "chip": chip_name,
        "serial": serial,
        "backup_time": __import__("datetime").datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "partitions": entries,
    }
