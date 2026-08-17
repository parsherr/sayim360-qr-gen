from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QVBoxLayout, QLabel, QTableWidget, QTableWidgetItem,
    QHBoxLayout, QPushButton, QHeaderView
)


class ErrorDialog(QDialog):
    def __init__(self, error_rows: list[dict], parent=None):
        super().__init__(parent)
        self.setWindowTitle("⚠ Bazı Satırlarda Hata Var")
        self.setMinimumWidth(580)

        layout = QVBoxLayout(self)

        layout.addWidget(QLabel(
            "Aşağıdaki satırlar üretilemedi ve baskıya dahil edilmeyecek:"
        ))

        table = QTableWidget(len(error_rows), 3)
        table.setHorizontalHeaderLabels(["Satır", "BarkodNo", "Sebep"])
        table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        table.setSelectionMode(QTableWidget.SelectionMode.NoSelection)

        for i, row in enumerate(error_rows):
            table.setItem(i, 0, QTableWidgetItem(str(row.get("_row_num", "-"))))
            table.setItem(i, 1, QTableWidgetItem(row.get("BarkodNo", "-")))
            table.setItem(i, 2, QTableWidgetItem(row.get("_error", "")))

        table.resizeColumnsToContents()
        layout.addWidget(table)

        valid_count = 0  # populated externally if needed
        layout.addWidget(QLabel(
            f"Hatalı satır sayısı: {len(error_rows)} — baskıdan çıkarılacak."
        ))

        btn_row = QHBoxLayout()
        btn_print = QPushButton("✓ Yine de Yazdır")
        btn_print.clicked.connect(self.accept)
        btn_cancel = QPushButton("✗ İptal Et")
        btn_cancel.clicked.connect(self.reject)
        btn_row.addWidget(btn_print)
        btn_row.addWidget(btn_cancel)
        layout.addLayout(btn_row)