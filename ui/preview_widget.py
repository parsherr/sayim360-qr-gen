import os

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QWidget, QScrollArea, QHBoxLayout, QLabel, QVBoxLayout, QFrame, QDialog
)

PREVIEW_SIZE = 150  # px per preview thumbnail


class _LabelCard(QWidget):
    def __init__(self, row: dict, png_path: str | None, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(2)
        layout.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self._img_label = QLabel()
        self._img_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._img_label.setFixedSize(PREVIEW_SIZE, PREVIEW_SIZE)
        self._img_label.setFrameShape(QFrame.Shape.Box)
        self._img_label.setStyleSheet("border: 1px solid #ccc; background: white;")

        if png_path and os.path.isfile(png_path):
            pix = QPixmap(png_path).scaled(
                PREVIEW_SIZE, PREVIEW_SIZE,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
            self._img_label.setPixmap(pix)
            self._img_label.setCursor(Qt.CursorShape.PointingHandCursor)
            self._img_label.mousePressEvent = lambda e: self._open_large(png_path)
        else:
            self._img_label.setText("Henüz\nüretilmedi")
            self._img_label.setStyleSheet(
                "border: 1px solid #ccc; background: #f9f9f9; color: #999; font-size: 11px;"
            )

        layout.addWidget(self._img_label)

        barkod = row.get("BarkodNo", "")
        lbl = QLabel(barkod)
        lbl.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lbl.setStyleSheet("font-size: 10px; color: #444;")
        layout.addWidget(lbl)

    def _open_large(self, path: str):
        dlg = QDialog(self)
        dlg.setWindowTitle(os.path.basename(path))
        dlg_layout = QVBoxLayout(dlg)
        lbl = QLabel()
        pix = QPixmap(path).scaled(500, 500, Qt.AspectRatioMode.KeepAspectRatio,
                                   Qt.TransformationMode.SmoothTransformation)
        lbl.setPixmap(pix)
        dlg_layout.addWidget(lbl)
        dlg.exec()


class PreviewWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        lbl = QLabel("ÖNİZLEME (seçili ilk 5 etiket)")
        lbl.setStyleSheet("font-weight: bold; font-size: 11px; color: #555; padding: 2px 4px;")
        layout.addWidget(lbl)

        self._scroll = QScrollArea()
        self._scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self._scroll.setWidgetResizable(True)
        self._scroll.setFixedHeight(PREVIEW_SIZE + 50)

        self._container = QWidget()
        self._container_layout = QHBoxLayout(self._container)
        self._container_layout.setContentsMargins(4, 4, 4, 4)
        self._container_layout.setSpacing(8)
        self._container_layout.addStretch()

        self._scroll.setWidget(self._container)
        layout.addWidget(self._scroll)

    def update_previews(self, rows: list[dict], output_dir: str):
        # Clear existing cards
        while self._container_layout.count() > 1:
            item = self._container_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for row in rows[:5]:
            barkod = row.get("BarkodNo", "").replace("/", "_")
            png_path = os.path.join(output_dir, f"{barkod}.png") if barkod else None
            card = _LabelCard(row, png_path)
            self._container_layout.insertWidget(self._container_layout.count() - 1, card)