from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QTableWidget,
                               QTableWidgetItem, QHeaderView, QPushButton, QLabel,
                               QLineEdit, QCheckBox)
from PySide6.QtCore import Qt, Signal
from core.logger import log


class PartitionPanel(QWidget):
    selection_changed = Signal(object)

    HEADERS = ["", "Partition", "Size", "Region", "Type"]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._partitions = []
        self._checkboxes = {}
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # Toolbar
        toolbar = QHBoxLayout()

        self._search_input = QLineEdit()
        self._search_input.setPlaceholderText("Search partitions...")
        self._search_input.textChanged.connect(self._filter)
        toolbar.addWidget(self._search_input)

        self._select_all_btn = QPushButton("All")
        self._select_all_btn.setObjectName("btnSmall")
        self._select_all_btn.clicked.connect(lambda: self._set_all(True))
        toolbar.addWidget(self._select_all_btn)

        self._deselect_all_btn = QPushButton("None")
        self._deselect_all_btn.setObjectName("btnSmall")
        self._deselect_all_btn.clicked.connect(lambda: self._set_all(False))
        toolbar.addWidget(self._deselect_all_btn)

        self._select_essential_btn = QPushButton("Essential")
        self._select_essential_btn.setObjectName("btnSmall")
        self._select_essential_btn.clicked.connect(self._select_essential)
        toolbar.addWidget(self._select_essential_btn)

        self._count_label = QLabel("0 selected")
        self._count_label.setStyleSheet("color: #8b949e;")
        toolbar.addWidget(self._count_label)
        toolbar.addStretch()

        layout.addLayout(toolbar)

        # Table
        self._table = QTableWidget()
        self._table.setColumnCount(len(self.HEADERS))
        self._table.setHorizontalHeaderLabels(self.HEADERS)
        self._table.horizontalHeader().setStretchLastSection(True)
        self._table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self._table.setSelectionBehavior(QTableWidget.SelectRows)
        self._table.setSelectionMode(QTableWidget.NoSelection)
        self._table.verticalHeader().setVisible(False)
        self._table.setAlternatingRowColors(True)
        layout.addWidget(self._table)

    def set_partitions(self, partitions: list):
        self._partitions = partitions
        self._checkboxes.clear()
        self._table.setRowCount(0)

        for i, part in enumerate(partitions):
            row = self._table.rowCount()
            self._table.insertRow(row)

            cb = QCheckBox()
            cb.stateChanged.connect(lambda state, r=row: self._on_check_changed(r))
            self._checkboxes[row] = cb
            cw = QWidget()
            cl = QHBoxLayout(cw)
            cl.addWidget(cb)
            cl.setAlignment(Qt.AlignCenter)
            cl.setContentsMargins(0, 0, 0, 0)
            self._table.setCellWidget(row, 0, cw)

            self._table.setItem(row, 1, QTableWidgetItem(part.get("name", "")))
            self._table.setItem(row, 2, QTableWidgetItem(self._format_size(part.get("size", 0))))
            self._table.setItem(row, 3, QTableWidgetItem(part.get("region", "")))
            self._table.setItem(row, 4, QTableWidgetItem(part.get("type", "GPT")))

        self._update_count()

    def _format_size(self, b: int) -> str:
        if b >= 1073741824:
            return f"{b / 1073741824:.2f} GB"
        if b >= 1048576:
            return f"{b / 1048576:.2f} MB"
        if b >= 1024:
            return f"{b / 1024:.2f} KB"
        return f"{b} B"

    def _filter(self, text: str):
        for row in range(self._table.rowCount()):
            item = self._table.item(row, 1)
            if item:
                self._table.setRowHidden(row, text.lower() not in item.text().lower())

    def _set_all(self, checked: bool):
        for row in range(self._table.rowCount()):
            if not self._table.isRowHidden(row):
                cb_widget = self._checkboxes.get(row)
                if cb_widget:
                    cb_widget.setChecked(checked)

    def _select_essential(self):
        self._set_all(False)
        essential = ["boot", "system", "vendor", "cust", "persist", "nvram",
                     "nvdata", "protect1", "protect2", "seccfg", "tee1", "tee2"]
        for row in range(self._table.rowCount()):
            item = self._table.item(row, 1)
            if item:
                name = item.text().lower()
                if any(e in name for e in essential):
                    cb = self._checkboxes.get(row)
                    if cb:
                        cb.setChecked(True)

    def _on_check_changed(self, row: int):
        self._update_count()
        selected = self.get_selected()
        self.selection_changed.emit(selected)

    def _update_count(self):
        count = sum(1 for row in range(self._table.rowCount())
                    if self._checkboxes.get(row) and self._checkboxes[row].isChecked())
        self._count_label.setText(f"{count} selected")

    def get_selected(self) -> list:
        names = []
        for row in range(self._table.rowCount()):
            cb = self._checkboxes.get(row)
            item = self._table.item(row, 1)
            if cb and cb.isChecked() and item:
                names.append(item.text())
        return names

    def clear(self):
        self._table.setRowCount(0)
        self._partitions = []
        self._checkboxes.clear()
        self._count_label.setText("0 selected")
