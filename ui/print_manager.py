import os

from PyQt6.QtCore import QRectF, QMarginsF
from PyQt6.QtGui import QImage, QPainter, QPageSize
from PyQt6.QtPrintSupport import QPrinter, QPrintDialog
from PyQt6.QtWidgets import QMessageBox
from PyQt6.QtCore import QSizeF


class PrintManager:
    def __init__(self, parent=None):
        self._parent = parent

    def print_labels(self, rows: list[dict], output_dir: str):
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)

        # Set paper size to 50mm x 50mm
        page_size = QPageSize(QSizeF(50, 50), QPageSize.Unit.Millimeter, "50x50mm")
        printer.setPageSize(page_size)
        printer.setPageMargins(QMarginsF(0, 0, 0, 0))
        printer.setFullPage(True)

        dlg = QPrintDialog(printer, self._parent)
        dlg.setWindowTitle("Etiket Yazdır")
        if dlg.exec() != QPrintDialog.DialogCode.Accepted:
            return

        painter = QPainter()
        if not painter.begin(printer):
            QMessageBox.critical(self._parent, "Baskı Hatası", "Yazıcıya bağlanılamadı.")
            return

        page_rect = printer.pageRect(QPrinter.Unit.DevicePixel)

        first_page = True
        for row in rows:
            barkod = row.get("BarkodNo", "").replace("/", "_")
            png_path = os.path.join(output_dir, f"{barkod}.png")
            if not os.path.isfile(png_path):
                continue

            if not first_page:
                printer.newPage()
            first_page = False

            img = QImage(png_path)
            target = QRectF(page_rect)
            painter.drawImage(target, img)

        painter.end()