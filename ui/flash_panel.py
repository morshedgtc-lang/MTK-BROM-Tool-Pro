import os
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
                               QLabel, QProgressBar, QGroupBox, QFileDialog,
                               QLineEdit, QTableWidget, QTableWidgetItem,
                               QHeaderView, QCheckBox, QFrame)
from PySide6.QtCore import Qt, Signal
from core.flash_engine import parse_scatter
from core.logger import log
from workers.flash_worker import FlashWorker


class FlashPanel(QWidget):
    flash_started = Signal()
    flash_finished = Signal(bool, str)

    def __init__(self, mtk_provider=None, parent=None):
        super().__init__(parent)
        self._mtk_provider = mtk_provider
        self._worker = None
        self._partitions = []
        self._checkboxes = {}
        self._build_ui()

    def set_mtk_provider(self, provider):
        self._mtk_provider = provider

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Scatter loader
        scatter_group = QGroupBox("Scatter File")
        sg = QHBoxLayout()
        self._scatter_path = QLineEdit()
        self._scatter_path.setPlaceholderText("Select scatter.txt...")
        sg.addWidget(self._scatter_path)
        self._browse_btn = QPushButton("Browse")
        self._browse_btn.clicked.connect(self._browse_scatter)
        sg.addWidget(self._browse_btn)
        self._load_btn = QPushButton("Load")
        self._load_btn.clicked.connect(self._load_scatter)
        sg.addWidget(self._load_btn)
        scatter_group.setLayout(sg)
        layout.addWidget(scatter_group)

        # Partition table
        self._table = QTableWidget()
        self._table.setColumnCount(4)
        self._table.setHorizontalHeaderLabels(["", "Partition", "Size", "File"])
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self._table.verticalHeader().setVisible(False)
        self._table.setAlternatingRowColors(True)
        layout.addWidget(self._table)

        # Select buttons
        sel = QHBoxLayout()
        self._all_btn = QPushButton("All")
        self._all_btn.setObjectName("btnSmall")
        self._all_btn.clicked.connect(lambda: self._set_all(True))
        sel.addWidget(self._all_btn)
        self._none_btn = QPushButton("None")
        self._none_btn.setObjectName("btnSmall")
        self._none_btn.clicked.connect(lambda: self._set_all(False))
        sel.addWidget(self._none_btn)
        self._sel_label = QLabel("0 selected")
        self._sel_label.setStyleSheet("color: #8b949e;")
        sel.addWidget(self._sel_label)
        sel.addStretch()
        layout.addLayout(sel)

        # Output dir and flash button
        flash_layout = QHBoxLayout()
        self._dir_path = QLineEdit()
        self._dir_path.setPlaceholderText("Firmware directory (default: scatter dir)")
        flash_layout.addWidget(self._dir_path)
        self._dir_btn = QPushButton("...")
        self._dir_btn.setObjectName("btnSmall")
        self._dir_btn.setFixedWidth(40)
        self._dir_btn.clicked.connect(self._browse_dir)
        flash_layout.addWidget(self._dir_btn)
        self._flash_btn = QPushButton("FLASH SELECTED")
        self._flash_btn.setObjectName("btnSuccess")
        self._flash_btn.setMinimumHeight(44)
        self._flash_btn.clicked.connect(self._start_flash)
        flash_layout.addWidget(self._flash_btn)
        layout.addLayout(flash_layout)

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

    def _browse_scatter(self):
        path, _ = QFileDialog.getOpenFileName(self, "Select scatter.txt",
                                               "", "Scatter (*.txt);;All (*)")
        if path:
            self._scatter_path.setText(path)
            self._load_scatter()

    def _browse_dir(self):
        d = QFileDialog.getExistingDirectory(self, "Select firmware directory")
        if d:
            self._dir_path.setText(d)

    def _load_scatter(self):
        path = self._scatter_path.text()
        if not os.path.exists(path):
            self._status.setText("File not found")
            return
        parts = parse_scatter(path)
        self._partitions = parts
        self._checkboxes.clear()
        self._table.setRowCount(0)

        for i, p in enumerate(parts):
            row = self._table.rowCount()
            self._table.insertRow(row)
            cb = QCheckBox()
            self._checkboxes[row] = cb
            cw = QWidget()
            cl = QHBoxLayout(cw)
            cl.addWidget(cb)
            cl.setAlignment(Qt.AlignCenter)
            cl.setContentsMargins(0, 0, 0, 0)
            self._table.setCellWidget(row, 0, cw)
            self._table.setItem(row, 1, QTableWidgetItem(p["name"]))
            self._table.setItem(row, 2, QTableWidgetItem(self._fmt(p["size"])))
            self._table.setItem(row, 3, QTableWidgetItem(p.get("file_name", f"{p['name']}.bin")))

        default_dir = self._dir_path.text()
        if not default_dir:
            self._dir_path.setText(os.path.dirname(path))

        self._update_sel()
        self._status.setText(f"Loaded {len(parts)} partitions from scatter")

    def _fmt(self, b):
        if b >= 1073741824: return f"{b/1073741824:.2f} GB"
        if b >= 1048576: return f"{b/1048576:.2f} MB"
        if b >= 1024: return f"{b/1024:.2f} KB"
        return f"{b} B"

    def _set_all(self, val):
        for row in range(self._table.rowCount()):
            cb = self._checkboxes.get(row)
            if cb:
                cb.setChecked(val)
        self._update_sel()

    def _update_sel(self):
        count = sum(1 for r in range(self._table.rowCount())
                    if self._checkboxes.get(r) and self._checkboxes[r].isChecked())
        self._sel_label.setText(f"{count} selected")

    def _get_selected(self):
        names = []
        for r in range(self._table.rowCount()):
            cb = self._checkboxes.get(r)
            if cb and cb.isChecked():
                item = self._table.item(r, 1)
                if item:
                    names.append(item.text())
        return names

    def _start_flash(self):
        selected = self._get_selected()
        if not selected:
            self._status.setText("No partitions selected")
            return

        provider = self._mtk_provider() if callable(self._mtk_provider) else self._mtk_provider
        if not provider or not provider.get("mtk") or not provider.get("da_handler"):
            self._status.setText("Not connected to device (scan + connect first)")
            return

        scatter = self._scatter_path.text()
        directory = self._dir_path.text()

        self._flash_btn.setEnabled(False)
        self._flash_btn.setText("FLASHING...")
        self._progress.setValue(0)

        self._worker = FlashWorker(
            mtk=provider["mtk"], da_handler=provider["da_handler"],
            scatter_path=scatter if os.path.exists(scatter) else "",
            directory=directory, partitions=selected
        )
        self._worker.progress.connect(self._on_progress)
        self._worker.partition_done.connect(self._on_part_done)
        self._worker.finished.connect(self._on_finished)
        self._worker.error.connect(self._on_error)
        self._worker.start()
        self.flash_started.emit()

    def _on_progress(self, pct, msg):
        self._progress.setValue(pct)
        self._progress.setFormat(f"{pct}% - {msg}")
        self._status.setText(msg)

    def _on_part_done(self, name, ok):
        log.info("FLASH", f"{name}: {'OK' if ok else 'FAIL'}")

    def _on_finished(self, ok, msg):
        self._flash_btn.setEnabled(True)
        self._flash_btn.setText("FLASH SELECTED")
        self._status.setText(f"{'OK' if ok else 'FAIL'}: {msg}")

    def _on_error(self, msg):
        self._flash_btn.setEnabled(True)
        self._flash_btn.setText("FLASH SELECTED")
        self._status.setText(f"Error: {msg}")
