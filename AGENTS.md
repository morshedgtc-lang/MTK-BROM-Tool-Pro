# MTK BROM Tool — Agent Guide

## Overview
Standalone Python tool for MediaTek BROM (BootROM) mode device operations.
Wraps mtkclient as a backend library with a PySide6 dark-theme GUI.

## Quick Start
```powershell
cd D:\mi flash tools\MTK_BROM_Tool
python main.py
```

## Prerequisites
- Python 3.12+
- mtkclient (`pip install -e D:\mi flash tools\mtkclient`)
- PySide6 (installed as mtkclient dependency)
- libusb drivers for BROM COM access

## Architecture

```
MTK_BROM_Tool/
│
├── main.py                 # Entry point, app init
├── AGENTS.md               # This file
│
├── core/
│   ├── logger.py           # Logging system (file + ring buffer + color console)
│   ├── usb_detector.py     # COM port scanning via mtkclient Port
│   ├── da_loader.py        # DA auto-select by chip HW code
│   ├── brom_engine.py      # MTK session: connect, DA load, read flash
│   └── partition_manager.py # GPT read → partition list
│
├── workers/
│   ├── scan_worker.py      # QThread: async USB scan
│   └── backup_worker.py    # QThread: async backup with progress signals
│
├── ui/
│   ├── main_window.py      # QTabWidget assembles all panels
│   ├── device_panel.py     # Scan button, chip info
│   ├── partition_panel.py  # QTableWidget with checkboxes
│   ├── action_panel.py     # Backup controls, progress
│   └── log_panel.py        # Log console widget
│
├── assets/
│   └── styles.qss          # Dark theme stylesheet
│
└── logs/                   # Auto-created at runtime
```

## Layers

| Layer | Path | Technology |
|-------|------|-----------|
| UI | `ui/*.py` | PySide6 QWidgets |
| Workers | `workers/*.py` | QThread + signals |
| Core Engine | `core/*.py` | mtkclient wrappers |
| Hardware | (mtkclient) | pyusb + libusb |

## DA Loading Flow
```
1. usb_detector.scan()        → finds COM port, detects BROM mode
2. brom_engine.connect()      → BROM handshake, reads chip config
3. da_loader.select_da(chip)  → picks correct DA from mtkclient library
4. brom_engine.load_da(da)    → sends DA to device SRAM, executes
5. brom_engine.read_gpt()     → reads GPT partition table
6. brom_engine.read_flash()   → reads partition by name
```

## Backup Output Format
```
{backup_dir}/
├── preloader.bin
├── boot.img
├── recovery.img
├── ...
├── scatter.txt          (SP Flash Tool compatible)
├── manifest.json        (SHA256 + metadata)
└── sha256.txt           (checksums)
```

## Signal Flow (Threading)
```
[SCAN] button
  → scan_worker.start()
  → usb_detector.scan()
  → signal: scan_result(device_info)
  → device_panel updates UI

[BACKUP SELECTED] button
  → backup_worker.start()
  → for each partition:
      → brom_engine.read_flash(name, callback)
      → signal: progress(percent, status)
      → save .img
  → signal: done(success, path)
  → action_panel updates UI
```

## Key Methods

| Module | Method | Description |
|--------|--------|-------------|
| usb_detector | `scan()` | Returns list of detected MTK COM ports |
| brom_engine | `connect(port)` | BROM handshake, returns chip config |
| brom_engine | `load_da(path)` | Load DA to SRAM |
| brom_engine | `read_gpt()` | Returns list of partitions |
| brom_engine | `read_flash(name, callback)` | Read partition → bytes |
| da_loader | `select_da(hw_code)` | Returns DA file path |
| partition_manager | `to_scatter(parts)` | Generates scatter.txt content |

## Known Limitations
- SLA/DAA locked devices need auth files (`--auth`)
- Some newer chips (MT67xx, MT68xx) may need preloader dumping first
- Read-only operations only in this version (no flash/write)
- Device must be in BROM mode (power off + connect USB)
