from PyQt6.QtCore import pyqtSignal
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QComboBox, QLineEdit,
    QPushButton, QCheckBox, QFrame,
)


class FilterPanel(QWidget):
    filter_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)
        layout.setSpacing(8)

        lbl = QLabel("FİLTRELER")
        lbl.setStyleSheet("font-weight: bold; font-size: 11px; color: #555;")
        layout.addWidget(lbl)

        sep = QFrame()
        sep.setFrameShape(QFrame.Shape.HLine)
        layout.addWidget(sep)

        layout.addWidget(QLabel("Firma:"))
        self._combo_firma = QComboBox()
        self._combo_firma.currentTextChanged.connect(self._emit)
        layout.addWidget(self._combo_firma)

        layout.addWidget(QLabel("KAT:"))
        self._combo_kat = QComboBox()
        self._combo_kat.currentTextChanged.connect(self._emit)
        layout.addWidget(self._combo_kat)

        layout.addWidget(QLabel("Mahal:"))
        self._combo_mahal = QComboBox()
        self._combo_mahal.currentTextChanged.connect(self._emit)
        layout.addWidget(self._combo_mahal)

        layout.addWidget(QLabel("Arama:"))
        self._search = QLineEdit()
        self._search.setPlaceholderText("Barkod, marka, model...")
        self._search.textChanged.connect(self._emit)
        layout.addWidget(self._search)

        self._only_errors = QCheckBox("Sadece hatalıları göster")
        self._only_errors.stateChanged.connect(self._emit)
        layout.addWidget(self._only_errors)

        self._btn_reset = QPushButton("↺ Filtreleri Sıfırla")
        self._btn_reset.clicked.connect(self._reset)
        layout.addWidget(self._btn_reset)

        layout.addStretch()

    def populate(self, firmas: list, kats: list, mahals: list):
        self._block(True)
        for combo, values in [
            (self._combo_firma, firmas),
            (self._combo_kat, kats),
            (self._combo_mahal, mahals),
        ]:
            combo.clear()
            combo.addItem("Tümü")
            combo.addItems(values)
        self._block(False)
        self.filter_changed.emit()

    def firma(self) -> str:
        v = self._combo_firma.currentText()
        return "" if v == "Tümü" else v

    def kat(self) -> str:
        v = self._combo_kat.currentText()
        return "" if v == "Tümü" else v

    def mahal(self) -> str:
        v = self._combo_mahal.currentText()
        return "" if v == "Tümü" else v

    def search(self) -> str:
        return self._search.text().strip()

    def only_errors(self) -> bool:
        return self._only_errors.isChecked()

    def _reset(self):
        self._block(True)
        self._combo_firma.setCurrentIndex(0)
        self._combo_kat.setCurrentIndex(0)
        self._combo_mahal.setCurrentIndex(0)
        self._search.clear()
        self._only_errors.setChecked(False)
        self._block(False)
        self.filter_changed.emit()

    def _emit(self):
        self.filter_changed.emit()

    def _block(self, state: bool):
        for w in [self._combo_firma, self._combo_kat, self._combo_mahal, self._search, self._only_errors]:
            w.blockSignals(state)