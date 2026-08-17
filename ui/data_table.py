from PyQt6.QtCore import Qt, pyqtSignal, QSortFilterProxyModel
from PyQt6.QtGui import QStandardItemModel, QStandardItem
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QTableView, QHeaderView, QAbstractItemView
)

COLUMNS = ["#", "✓", "Firma", "KAT", "Mahal", "BarkodNo", "MalzemeCinsi", "Marka", "Model"]
COL_IDX = {name: i for i, name in enumerate(COLUMNS)}

_SEARCH_FIELDS = ["BarkodNo", "MalzemeCinsi", "Marka", "Model", "Firma"]


class _FilterProxy(QSortFilterProxyModel):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._firma = ""
        self._kat = ""
        self._mahal = ""
        self._search = ""
        self._only_errors = False
        self._source_rows: list[dict] = []

    def set_source_rows(self, rows: list[dict]):
        self._source_rows = rows

    def set_filters(self, firma: str, kat: str, mahal: str, search: str, only_errors: bool):
        self._firma = firma
        self._kat = kat
        self._mahal = mahal
        self._search = search.lower()
        self._only_errors = only_errors
        self.invalidateFilter()

    def filterAcceptsRow(self, source_row: int, source_parent):
        if source_row >= len(self._source_rows):
            return True
        row = self._source_rows[source_row]

        if self._firma and row.get("Firma") != self._firma:
            return False
        if self._kat and row.get("KAT") != self._kat:
            return False
        if self._mahal and row.get("Mahal") != self._mahal:
            return False
        if self._only_errors and not row.get("_error"):
            return False
        if self._search:
            combined = " ".join(row.get(f, "") for f in _SEARCH_FIELDS).lower()
            if self._search not in combined:
                return False
        return True


class DataTableWidget(QWidget):
    selection_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self._rows: list[dict] = []
        self._model = QStandardItemModel()
        self._proxy = _FilterProxy()
        self._proxy.setSourceModel(self._model)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        self._view = QTableView()
        self._view.setModel(self._proxy)
        self._view.setSelectionMode(QAbstractItemView.SelectionMode.NoSelection)
        self._view.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self._view.setAlternatingRowColors(True)
        self._view.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        self._view.horizontalHeader().setStretchLastSection(True)
        self._view.verticalHeader().setVisible(False)
        layout.addWidget(self._view)

        self._model.itemChanged.connect(self._on_item_changed)

    def load_rows(self, rows: list[dict]):
        self._rows = rows
        self._proxy.set_source_rows(rows)
        self._model.clear()
        self._model.setHorizontalHeaderLabels(COLUMNS)

        for i, row in enumerate(rows):
            num_item = QStandardItem(str(i + 1))
            num_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
            num_item.setFlags(Qt.ItemFlag.ItemIsEnabled)

            check_item = QStandardItem()
            check_item.setCheckable(True)
            check_item.setCheckState(Qt.CheckState.Checked)
            check_item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)

            firma_item = QStandardItem(row.get("Firma", ""))
            kat_item = QStandardItem(row.get("KAT", ""))
            mahal_item = QStandardItem(row.get("Mahal", ""))
            barkod_item = QStandardItem(row.get("BarkodNo", ""))
            malzeme_item = QStandardItem(row.get("MalzemeCinsi", ""))
            marka_item = QStandardItem(row.get("Marka", ""))
            model_item = QStandardItem(row.get("Model", ""))

            for item in [firma_item, kat_item, mahal_item, barkod_item, malzeme_item, marka_item, model_item]:
                item.setFlags(Qt.ItemFlag.ItemIsEnabled)

            # Mark error rows with red foreground
            if row.get("_error"):
                from PyQt6.QtGui import QColor
                for item in [firma_item, kat_item, mahal_item, barkod_item, malzeme_item, marka_item, model_item]:
                    item.setForeground(QColor("#cc0000"))

            self._model.appendRow([
                num_item, check_item, firma_item, kat_item, mahal_item,
                barkod_item, malzeme_item, marka_item, model_item
            ])

        self._view.resizeColumnsToContents()
        self._view.setColumnWidth(COL_IDX["#"], 40)
        self._view.setColumnWidth(COL_IDX["✓"], 40)

    def apply_filter(self, firma: str, kat: str, mahal: str, search: str, only_errors: bool):
        self._proxy.set_filters(firma, kat, mahal, search, only_errors)

    def selected_rows(self) -> list[dict]:
        result = []
        for proxy_row in range(self._proxy.rowCount()):
            source_row = self._proxy.mapToSource(self._proxy.index(proxy_row, 0)).row()
            check_item = self._model.item(source_row, COL_IDX["✓"])
            if check_item and check_item.checkState() == Qt.CheckState.Checked:
                result.append(self._rows[source_row])
        return result

    def selected_count(self) -> int:
        return len(self.selected_rows())

    def visible_count(self) -> int:
        return self._proxy.rowCount()

    def _on_item_changed(self, item: QStandardItem):
        if item.column() == COL_IDX["✓"]:
            self.selection_changed.emit()