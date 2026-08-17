import logging
import os
from PyQt6.QtCore import QThread, pyqtSignal

from core.qr_generator import LabelGenerator

LOG_FILE = os.path.join(os.path.dirname(os.path.dirname(__file__)), "errors.log")


class GeneratorWorker(QThread):
    progress = pyqtSignal(int, int)       # (completed, total)
    error_occurred = pyqtSignal(str)       # human-readable error message
    finished = pyqtSignal(list)            # list of error dicts

    def __init__(self, rows: list[dict], output_dir: str = None, parent=None):
        super().__init__(parent)
        self._rows = rows
        self._stop_flag = False
        self._errors: list[dict] = []
        self._output_dir = output_dir
        self._generator = None

    def stop(self):
        self._stop_flag = True

    def run(self):
        total = len(self._rows)
        self._errors = []
        self._generator = LabelGenerator(self._output_dir) if self._output_dir else LabelGenerator()

        # Set up error log
        logging.basicConfig(
            filename=LOG_FILE,
            filemode="w",
            level=logging.WARNING,
            format="%(message)s",
            encoding="utf-8",
        )

        completed = 0
        for row in self._rows:
            if self._stop_flag:
                break

            row_num = row.get("_row_num", "?")
            barkod = row.get("BarkodNo", "-")

            # Skip rows already marked with errors from Excel reading
            if row.get("_error"):
                msg = f"Satır {row_num} | BarkodNo: {barkod} | Sebep: {row['_error']}"
                logging.warning(msg)
                self._errors.append({
                    "row_num": row_num,
                    "barkod": barkod,
                    "reason": row["_error"],
                })
                self.error_occurred.emit(msg)
                completed += 1
                if completed % 100 == 0:
                    self.progress.emit(completed, total)
                continue

            try:
                self._generator.save(row)
            except Exception as e:
                msg = f"Satır {row_num} | BarkodNo: {barkod} | Sebep: {e}"
                logging.warning(msg)
                self._errors.append({
                    "row_num": row_num,
                    "barkod": barkod,
                    "reason": str(e),
                })
                self.error_occurred.emit(msg)

            completed += 1
            if completed % 100 == 0 or completed == total:
                self.progress.emit(completed, total)

        self.finished.emit(self._errors)