#!/usr/bin/env python3
"""
MTK BROM Tool — Standalone utility for MediaTek BROM flash operations.
Pandora-style dark theme UI built with PySide6 and mtkclient backend.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "mtkclient"))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt

from ui.main_window import MainWindow
from core.logger import log


def main():
    # High-DPI support
    QApplication.setHighDpiScaleFactorRoundingPolicy(
        Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
    )

    app = QApplication(sys.argv)
    app.setApplicationName("MTK BROM Tool")
    app.setApplicationVersion("1.0")
    app.setOrganizationName("MTKTool")

    # Load stylesheet
    qss_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "styles.qss")
    if os.path.exists(qss_path):
        with open(qss_path, "r") as f:
            app.setStyleSheet(f.read())
        log.info("UI", f"Loaded stylesheet: {qss_path}")
    else:
        log.warn("UI", f"Stylesheet not found: {qss_path}")

    # Launch
    window = MainWindow()
    window.show()
    log.info("APP", "MTK BROM Tool started")

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
