from PySide6.QtWidgets import QTextEdit
from PySide6.QtCore import Qt, QTimer
from core.logger import log


class LogPanel(QTextEdit):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setReadOnly(True)
        self.setPlaceholderText("Log output will appear here...")
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._refresh)
        self._timer.start(500)

    def _refresh(self):
        lines = log.get_recent(200)
        text = "\n".join(lines)
        if text != self.toPlainText():
            self.setPlainText(text)
            cursor = self.textCursor()
            cursor.movePosition(cursor.MoveOperation.End)
            self.setTextCursor(cursor)

    def stop(self):
        self._timer.stop()
