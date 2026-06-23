import os
from datetime import datetime

from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                               QLabel, QProgressBar, QCheckBox, QGroupBox,
                               QFileDialog, QLineEdit, QFrame)
from PySide6.QtCore import Qt, Signal
from core.logger import log
from workers.backup_worker import BackupWorker


class ActionPanel(QWidget):
    backup_started = Signal()
    backup_finished = Signal(bool, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._worker = None
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Options group
        opt_group = QGroupBox("Backup Options")
        opt_layout = QVBoxLayout()

        self._verify_cb = QCheckBox("Verify SHA256")
        self._verify_cb.setChecked(True)
        opt_layout.addWidget(self._verify_cb)

        self._manifest_cb = QCheckBox("Generate manifest.json")
        self._manifest_cb.setChecked(True)
        opt_layout.addWidget(self._manifest_cb)

        self._scatter_cb = QCheckBox("Generate scatter.txt (SP Flash Tool)")
        self._scatter_cb.setChecked(True)
        opt_layout.addWidget(self._scatter_cb)

        opt_group.setLayout(opt_layout)
        layout.addWidget(opt_group)

        # Output path
        path_layout = QHBoxLayout()
        self._output_path = QLineEdit()
        default_dir = os.path.join(os.path.expanduser("~"), "Desktop",
                                   f"MTK_Backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}")
        self._output_path.setText(default_dir)
        path_layout.addWidget(self._output_path)

        self._browse_btn = QPushButton("...")
        self._browse_btn.setObjectName("btnSmall")
        self._browse_btn.setFixedWidth(40)
        self._browse_btn.clicked.connect(self._browse)
        path_layout.addWidget(self._browse_btn)
        layout.addLayout(path_layout)

        # Action buttons
        btn_layout = QHBoxLayout()
        self._start_btn = QPushButton("▶  START BACKUP")
        self._start_btn.setObjectName("btnSuccess")
        self._start_btn.setMinimumHeight(44)
        self._start_btn.clicked.connect(self._start_backup)
        btn_layout.addWidget(self._start_btn)

        self._cancel_btn = QPushButton("✕  CANCEL")
        self._cancel_btn.setObjectName("btnDanger")
        self._cancel_btn.setMinimumHeight(44)
        self._cancel_btn.setEnabled(False)
        self._cancel_btn.clicked.connect(self._cancel_backup)
        btn_layout.addWidget(self._cancel_btn)
        layout.addLayout(btn_layout)

        # Progress
        self._progress_bar = QProgressBar()
        self._progress_bar.setRange(0, 100)
        self._progress_bar.setValue(0)
        self._progress_bar.setTextVisible(True)
        self._progress_bar.setMinimumHeight(26)
        layout.addWidget(self._progress_bar)

        self._status_label = QLabel("Ready")
        self._status_label.setAlignment(Qt.AlignCenter)
        self._status_label.setStyleSheet("font-size: 13px; color: #8b949e;")
        layout.addWidget(self._status_label)

        layout.addStretch()

    def _browse(self):
        d = QFileDialog.getExistingDirectory(self, "Select output directory")
        if d:
            self._output_path.setText(d)

    def set_partitions(self, names: list):
        self._partition_names = names

    def _start_backup(self):
        names = getattr(self, '_partition_names', [])
        if not names:
            log.warn("BACKUP", "No partitions selected")
            self._status_label.setText("No partitions selected")
            return

        out_dir = self._output_path.text()
        if not out_dir:
            log.warn("BACKUP", "No output directory")
            return

        self._start_btn.setEnabled(False)
        self._cancel_btn.setEnabled(True)
        self._progress_bar.setValue(0)

        self._worker = BackupWorker(
            partitions=names,
            output_dir=out_dir,
            generate_scatter=self._scatter_cb.isChecked(),
            generate_manifest=self._manifest_cb.isChecked(),
            verify_sha256=self._verify_cb.isChecked(),
        )
        self._worker.progress.connect(self._on_progress)
        self._worker.partition_done.connect(self._on_partition_done)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()
        self.backup_started.emit()

    def _cancel_backup(self):
        if self._worker:
            self._worker.cancel()
        self._cancel_btn.setEnabled(False)
        self._status_label.setText("Cancelling...")

    def _on_progress(self, pct: int, msg: str):
        self._progress_bar.setValue(pct)
        self._progress_bar.setFormat(f"{pct}% - {msg}")
        self._status_label.setText(msg)

    def _on_partition_done(self, name: str, ok: bool, size: int):
        pass

    def _on_finished(self, ok: bool, msg: str):
        self._start_btn.setEnabled(True)
        self._cancel_btn.setEnabled(False)
        self._status_label.setText(f"{'✅' if ok else '❌'} {msg}")
        if not ok:
            self._progress_bar.setFormat(f"Failed - {msg}")
        self.backup_finished.emit(ok, msg)

    def _on_error(self, msg: str):
        self._status_label.setText(f"Error: {msg}")
        self._status_label.setStyleSheet("font-size: 13px; color: #da3633;")

    def reset(self):
        self._start_btn.setEnabled(True)
        self._cancel_btn.setEnabled(False)
        self._progress_bar.setValue(0)
        self._status_label.setText("Ready")
        self._status_label.setStyleSheet("font-size: 13px; color: #8b949e;")
