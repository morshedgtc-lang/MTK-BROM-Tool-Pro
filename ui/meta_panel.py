from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                               QLabel, QProgressBar, QGroupBox, QLineEdit,
                               QTextEdit, QGridLayout, QFrame)
from PySide6.QtCore import Qt, Signal
from core.logger import log
from workers.meta_worker import MetaWorker


class MetaPanel(QWidget):
    meta_started = Signal()
    meta_finished = Signal(bool, str)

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

        # META Mode entry
        meta_group = QGroupBox("META Mode")
        meta_layout = QVBoxLayout()
        self._meta_warn = QLabel("⚠ Device will disconnect and reconnect in META mode")
        self._meta_warn.setStyleSheet("color: #f59e0b; font-size: 12px;")
        meta_layout.addWidget(self._meta_warn)
        meta_btn_row = QHBoxLayout()
        self._meta_btn = QPushButton("ENTER META MODE (USB)")
        self._meta_btn.setMinimumHeight(40)
        self._meta_btn.clicked.connect(lambda: self._run_meta("enter_meta"))
        meta_btn_row.addWidget(self._meta_btn)
        self._meta_wdg_btn = QPushButton("META WDG")
        self._meta_wdg_btn.setMinimumHeight(40)
        self._meta_wdg_btn.setObjectName("btnSecondary")
        self._meta_wdg_btn.clicked.connect(self._run_meta_wdg)
        meta_btn_row.addWidget(self._meta_wdg_btn)
        meta_layout.addLayout(meta_btn_row)
        meta_group.setLayout(meta_layout)
        layout.addWidget(meta_group)

        # IMEI group
        imei_group = QGroupBox("IMEI / SN")
        imei_grid = QGridLayout()

        # AES / Seed keys
        imei_grid.addWidget(QLabel("AES Key (hex):"), 0, 0)
        self._aes_input = QLineEdit("00000000000000000000000000000000")
        imei_grid.addWidget(self._aes_input, 0, 1)
        imei_grid.addWidget(QLabel("Seed (hex):"), 1, 0)
        self._seed_input = QLineEdit("00000000000000000000000000000000")
        imei_grid.addWidget(self._seed_input, 1, 1)

        # Read IMEI
        self._read_imei_btn = QPushButton("READ IMEI")
        self._read_imei_btn.setMinimumHeight(36)
        self._read_imei_btn.clicked.connect(lambda: self._run_meta("read_imei"))
        imei_grid.addWidget(self._read_imei_btn, 2, 0, 1, 2)

        # IMEI display
        self._imei_display = QTextEdit()
        self._imei_display.setReadOnly(True)
        self._imei_display.setMaximumHeight(80)
        self._imei_display.setPlaceholderText("IMEI values will appear here...")
        imei_grid.addWidget(self._imei_display, 3, 0, 1, 2)

        # Write IMEI
        imei_grid.addWidget(QLabel("New IMEI 1:"), 4, 0)
        self._imei1_input = QLineEdit()
        self._imei1_input.setPlaceholderText("15 digits")
        imei_grid.addWidget(self._imei1_input, 4, 1)
        imei_grid.addWidget(QLabel("New IMEI 2:"), 5, 0)
        self._imei2_input = QLineEdit()
        self._imei2_input.setPlaceholderText("15 digits")
        imei_grid.addWidget(self._imei2_input, 5, 1)

        self._write_imei_btn = QPushButton("WRITE IMEI")
        self._write_imei_btn.setObjectName("btnDanger")
        self._write_imei_btn.setMinimumHeight(36)
        self._write_imei_btn.clicked.connect(self._write_imei)
        imei_grid.addWidget(self._write_imei_btn, 6, 0, 1, 2)

        imei_group.setLayout(imei_grid)
        layout.addWidget(imei_group)

        # Note
        note = QLabel("⚠ IMEI writing may require correct AES key and seed for the device.\n"
                      "Default keys work for most MediaTek devices.")
        note.setStyleSheet("color: #8b949e; font-size: 11px; padding: 4px;")
        note.setWordWrap(True)
        layout.addWidget(note)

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

    def _run_meta(self, op):
        provider = self._mtk_provider() if callable(self._mtk_provider) else self._mtk_provider
        if not provider or not provider.get("mtk"):
            self._status.setText("Not connected (scan + connect first)")
            return

        self._progress.setValue(0)

        self._worker = MetaWorker(
            mtk=provider["mtk"],
            operation=op,
            aeskey=self._aes_input.text(),
            seed=self._seed_input.text(),
        )
        self._worker.progress.connect(self._on_progress)
        self._worker.imei_read.connect(self._on_imei_read)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()
        self.meta_started.emit()

    def _run_meta_wdg(self):
        provider = self._mtk_provider() if callable(self._mtk_provider) else self._mtk_provider
        if not provider or not provider.get("mtk"):
            self._status.setText("Not connected")
            return
        try:
            from core.meta_engine import MetaEngine
            me = MetaEngine(provider["mtk"])
            ok = me.enter_meta_wdg()
            self._status.setText(f"META WDG: {'OK' if ok else 'FAILED'}")
        except Exception as e:
            self._status.setText(f"Error: {e}")

    def _write_imei(self):
        imei1 = self._imei1_input.text().strip()
        imei2 = self._imei2_input.text().strip()
        if not imei1 and not imei2:
            self._status.setText("Enter at least one IMEI")
            return

        provider = self._mtk_provider() if callable(self._mtk_provider) else self._mtk_provider
        if not provider or not provider.get("mtk"):
            self._status.setText("Not connected")
            return

        imeis = [i for i in [imei1, imei2] if i]
        self._progress.setValue(0)

        self._worker = MetaWorker(
            mtk=provider["mtk"],
            operation="write_imei",
            imeis=imeis,
            aeskey=self._aes_input.text(),
            seed=self._seed_input.text(),
        )
        self._worker.progress.connect(self._on_progress)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()

    def _on_progress(self, pct, msg):
        self._progress.setValue(pct)
        self._progress.setFormat(f"{pct}% - {msg}")
        self._status.setText(msg)

    def _on_imei_read(self, imeis):
        self._imei_display.clear()
        for i, imei in enumerate(imeis):
            self._imei_display.append(f"IMEI{i+1}: {imei}")

    def _on_finished(self, ok, msg):
        self._status.setText(f"{'OK' if ok else 'FAIL'}: {msg}")

    def _on_error(self, msg):
        self._status.setText(f"Error: {msg}")
