import os
import subprocess

from PyQt6.QtWidgets import QWidget, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout

LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "errors.log")


class LogPanel(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        self._text = QTextEdit()
        self._text.setReadOnly(True)
        self._text.setStyleSheet("font-family: monospace; font-size: 11px;")
        layout.addWidget(self._text)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self._btn_open = QPushButton("errors.log'u Aç")
        self._btn_open.clicked.connect(self._open_log)
        btn_row.addWidget(self._btn_open)
        layout.addLayout(btn_row)

    def append_error(self, msg: str):
        self._text.append(f"⚠ {msg}")

    def clear(self):
        self._text.clear()

    def _open_log(self):
        if os.path.isfile(LOG_FILE):
            subprocess.Popen(["xdg-open", LOG_FILE])