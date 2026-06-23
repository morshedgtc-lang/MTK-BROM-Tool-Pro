from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                               QLabel, QProgressBar, QGroupBox, QCheckBox,
                               QLineEdit, QTextEdit, QGridLayout)
from PySide6.QtCore import Qt, Signal
from core.logger import log
from workers.format_worker import FormatWorker


class FormatPanel(QWidget):
    format_started = Signal()
    format_finished = Signal(bool, str)

    FRP_PARTS = ["frp", "protect1", "protect2", "secro", "seccfg"]
    SAFE_PARTS = ["userdata", "cache"]

    def __init__(self, mtk_provider=None, parent=None):
        super().__init__(parent)
        self._mtk_provider = mtk_provider
        self._worker = None
        self._build_ui()

    def set_mtk_provider(self, provider):
        self._mtk_provider = provider

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # FRP group
        frp_group = QGroupBox("FRP Wipe")
        frp_layout = QVBoxLayout()
        self._frp_warn = QLabel("⚠ Wipes FRP + protect partitions to remove Google lock")
        self._frp_warn.setStyleSheet("color: #f59e0b; font-size: 12px; padding: 4px;")
        frp_layout.addWidget(self._frp_warn)
        self._frp_btn = QPushButton("WIPE FRP")
        self._frp_btn.setObjectName("btnDanger")
        self._frp_btn.setMinimumHeight(40)
        self._frp_btn.clicked.connect(lambda: self._start_format("frp"))
        frp_layout.addWidget(self._frp_btn)
        frp_group.setLayout(frp_layout)
        layout.addWidget(frp_group)

        # Safe format group
        safe_group = QGroupBox("Safe Format")
        safe_layout = QVBoxLayout()
        safe_layout.addWidget(QLabel("Format userdata / cache (safe - keeps system)"))
        self._userdata_cb = QCheckBox("Format userdata")
        self._userdata_cb.setChecked(True)
        safe_layout.addWidget(self._userdata_cb)
        self._cache_cb = QCheckBox("Format cache")
        self._cache_cb.setChecked(True)
        safe_layout.addWidget(self._cache_cb)
        self._safe_btn = QPushButton("SAFE FORMAT")
        self._safe_btn.setObjectName("btnSuccess")
        self._safe_btn.setMinimumHeight(40)
        self._safe_btn.clicked.connect(lambda: self._start_format("safe"))
        safe_layout.addWidget(self._safe_btn)
        safe_group.setLayout(safe_layout)
        layout.addWidget(safe_group)

        # Advanced format
        adv_group = QGroupBox("Advanced Format")
        adv_grid = QGridLayout()
        self._adv_input = QLineEdit()
        self._adv_input.setPlaceholderText("Partition names (comma-separated)")
        adv_grid.addWidget(QLabel("Partitions:"), 0, 0)
        adv_grid.addWidget(self._adv_input, 0, 1)
        self._adv_format_btn = QPushButton("Format")
        self._adv_format_btn.setObjectName("btnDanger")
        self._adv_format_btn.clicked.connect(lambda: self._start_format("adv"))
        adv_grid.addWidget(self._adv_format_btn, 0, 2)
        self._adv_zero_btn = QPushButton("Zero-Fill")
        self._adv_zero_btn.setObjectName("btnDanger")
        self._adv_zero_btn.clicked.connect(lambda: self._start_format("zero"))
        adv_grid.addWidget(self._adv_zero_btn, 0, 3)
        adv_group.setLayout(adv_grid)
        layout.addWidget(adv_group)

        # Progress
        self._progress = QProgressBar()
        self._progress.setRange(0, 100)
        self._progress.setValue(0)
        self._progress.setMinimumHeight(26)
        layout.addWidget(self._progress)

        self._status = QLabel("Ready")
        self._status.setAlignment(Qt.AlignCenter)
        self._status.setStyleSheet("font-size: 13px; color: #8b949e;")
        layout.addWidget(self._status)

        layout.addStretch()

    def _start_format(self, mode):
        provider = self._mtk_provider() if callable(self._mtk_provider) else self._mtk_provider
        if not provider or not provider.get("mtk") or not provider.get("da_handler"):
            self._status.setText("Not connected (scan + connect first)")
            return

        if mode == "frp":
            parts = self.FRP_PARTS
        elif mode == "safe":
            parts = []
            if self._userdata_cb.isChecked(): parts.append("userdata")
            if self._cache_cb.isChecked(): parts.append("cache")
            if not parts:
                self._status.setText("Select at least one partition")
                return
        elif mode == "adv":
            text = self._adv_input.text().strip()
            parts = [p.strip() for p in text.split(",") if p.strip()]
            if not parts:
                self._status.setText("Enter partition names")
                return
        elif mode == "zero":
            text = self._adv_input.text().strip()
            parts = [p.strip() for p in text.split(",") if p.strip()]
            if not parts:
                self._status.setText("Enter partition names")
                return
            mode = "zero"
        else:
            return

        fmt_mode = "frp" if mode == "frp" else ("zero" if mode == "zero" else "format")

        self._progress.setValue(0)
        self._status.setText(f"Formatting {len(parts)} partition(s)...")

        self._worker = FormatWorker(
            mtk=provider["mtk"], da_handler=provider["da_handler"],
            partitions=parts, mode=fmt_mode
        )
        self._worker.progress.connect(self._on_progress)
        self._worker.partition_done.connect(self._on_part_done)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()
        self.format_started.emit()

    def _on_progress(self, pct, msg):
        self._progress.setValue(pct)
        self._progress.setFormat(f"{pct}% - {msg}")
        self._status.setText(msg)

    def _on_part_done(self, name, ok):
        log.info("FORMAT", f"{name}: {'OK' if ok else 'FAIL'}")

    def _on_finished(self, ok, msg):
        self._status.setText(f"{'OK' if ok else 'FAIL'}: {msg}")

    def _on_error(self, msg):
        self._status.setText(f"Error: {msg}")
