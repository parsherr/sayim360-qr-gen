import os
import shutil

from PyQt6.QtCore import Qt, QSettings, QSize
from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QSplitter,
    QFileDialog, QStatusBar, QProgressBar, QLabel, QPushButton,
    QTabWidget, QToolBar, QMessageBox, QSizePolicy,
)

from core.excel_reader import ExcelReader, ExcelLoadError
from core.worker import GeneratorWorker
from ui.data_table import DataTableWidget
from ui.filter_panel import FilterPanel
from ui.preview_widget import PreviewWidget
from ui.log_panel import LogPanel
from ui.print_manager import PrintManager
from ui.error_dialog import ErrorDialog

PROJECT_DIR = os.path.dirname(os.path.dirname(__file__))
OUTPUT_DIR = os.path.join(PROJECT_DIR, "output")


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("QR Etiket Üretici")
        self.setMinimumSize(1100, 700)

        self._reader = ExcelReader()
        self._worker: GeneratorWorker | None = None
        self._all_rows: list[dict] = []
        self._errors: list[dict] = []
        self._settings = QSettings("qr-generator", "QREtiketUretici")

        self._build_ui()
        self._restore_settings()

    # ── UI Construction ──────────────────────────────────────────────────────

    def _build_ui(self):
        # Toolbar
        toolbar = QToolBar("Ana Araç Çubuğu")
        toolbar.setMovable(False)
        toolbar.setIconSize(QSize(20, 20))
        self.addToolBar(toolbar)

        self._btn_open = QPushButton("📂 Excel Dosyası Seç")
        self._btn_open.clicked.connect(self._on_open_excel)
        toolbar.addWidget(self._btn_open)

        self._lbl_filepath = QLabel("  Dosya seçilmedi")
        self._lbl_filepath.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        toolbar.addWidget(self._lbl_filepath)

        self._btn_reload = QPushButton("↺ Yenile")
        self._btn_reload.clicked.connect(self._on_reload)
        self._btn_reload.setEnabled(False)
        toolbar.addWidget(self._btn_reload)

        # Central widget
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(6, 6, 6, 6)
        main_layout.setSpacing(6)

        # Top splitter: filter panel + data table
        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setObjectName("main_splitter")

        self._filter_panel = FilterPanel()
        self._filter_panel.setFixedWidth(200)
        self._filter_panel.filter_changed.connect(self._on_filter_changed)
        splitter.addWidget(self._filter_panel)

        self._data_table = DataTableWidget()
        self._data_table.selection_changed.connect(self._on_selection_changed)
        splitter.addWidget(self._data_table)
        splitter.setStretchFactor(1, 1)

        main_layout.addWidget(splitter, stretch=3)

        # Preview area
        self._preview = PreviewWidget()
        main_layout.addWidget(self._preview, stretch=1)

        # Tab widget: Production + Error Log
        self._tabs = QTabWidget()
        self._tabs.setFixedHeight(130)

        # Production tab (bottom bar)
        prod_tab = QWidget()
        prod_layout = QVBoxLayout(prod_tab)
        prod_layout.setContentsMargins(6, 6, 6, 6)

        btn_row = QHBoxLayout()
        self._btn_generate = QPushButton("▶ QR Üret")
        self._btn_generate.setEnabled(False)
        self._btn_generate.clicked.connect(self._on_generate)
        btn_row.addWidget(self._btn_generate)

        self._btn_print = QPushButton("🖨 Yazdır")
        self._btn_print.setEnabled(False)
        self._btn_print.clicked.connect(self._on_print)
        btn_row.addWidget(self._btn_print)

        self._btn_open_output = QPushButton("📁 Çıktı Klasörünü Aç")
        self._btn_open_output.clicked.connect(self._on_open_output)
        btn_row.addWidget(self._btn_open_output)
        btn_row.addStretch()

        self._lbl_selection = QLabel("Seçili: 0 / Toplam: 0")
        btn_row.addWidget(self._lbl_selection)
        prod_layout.addLayout(btn_row)

        progress_row = QHBoxLayout()
        self._progress_bar = QProgressBar()
        self._progress_bar.setMinimum(0)
        self._progress_bar.setValue(0)
        progress_row.addWidget(self._progress_bar)
        self._lbl_progress = QLabel("0 / 0")
        progress_row.addWidget(self._lbl_progress)
        prod_layout.addLayout(progress_row)

        self._tabs.addTab(prod_tab, "Üretim")

        # Error log tab
        self._log_panel = LogPanel()
        self._tabs.addTab(self._log_panel, "Hata Günlüğü")

        main_layout.addWidget(self._tabs)

        # Status bar
        self._status_bar = QStatusBar()
        self.setStatusBar(self._status_bar)
        self._status_bar.showMessage("Hazır — Excel dosyası seçin.")

    # ── Settings ─────────────────────────────────────────────────────────────

    def _restore_settings(self):
        geom = self._settings.value("geometry")
        if geom:
            self.restoreGeometry(geom)
        splitter = self.findChild(QSplitter, "main_splitter")
        if splitter:
            state = self._settings.value("splitter_state")
            if state:
                splitter.restoreState(state)
        last_file = self._settings.value("last_excel", "")
        if last_file and os.path.isfile(last_file):
            self._load_excel(last_file)

    def closeEvent(self, event):
        self._settings.setValue("geometry", self.saveGeometry())
        splitter = self.findChild(QSplitter, "main_splitter")
        if splitter:
            self._settings.setValue("splitter_state", splitter.saveState())
        if self._worker and self._worker.isRunning():
            self._worker.stop()
            self._worker.wait(3000)
        event.accept()

    # ── Slots ─────────────────────────────────────────────────────────────────

    def _on_open_excel(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Excel Dosyası Seç", os.path.expanduser("~"), "Excel Dosyaları (*.xlsx *.xls)"
        )
        if not path:
            return
        dest = os.path.join(PROJECT_DIR, os.path.basename(path))
        if os.path.abspath(path) != os.path.abspath(dest):
            shutil.copy2(path, dest)
        self._settings.setValue("last_excel", dest)
        self._load_excel(dest)

    def _on_reload(self):
        last = self._settings.value("last_excel", "")
        if last and os.path.isfile(last):
            self._load_excel(last)

    def _load_excel(self, filepath: str):
        try:
            self._reader.load(filepath)
        except ExcelLoadError as e:
            QMessageBox.critical(self, "Excel Yükleme Hatası", str(e))
            return

        self._all_rows = list(self._reader.get_rows())
        self._errors = []
        self._log_panel.clear()
        self._tabs.setTabText(1, "Hata Günlüğü")

        firmas = sorted({r["Firma"] for r in self._all_rows if r["Firma"]})
        kats = sorted({r["KAT"] for r in self._all_rows if r["KAT"]})
        mahals = sorted({r["Mahal"] for r in self._all_rows if r["Mahal"]})
        self._filter_panel.populate(firmas, kats, mahals)

        self._data_table.load_rows(self._all_rows)
        self._update_selection_label()

        self._btn_reload.setEnabled(True)
        self._btn_generate.setEnabled(True)
        self._btn_print.setEnabled(True)

        self._lbl_filepath.setText(f"  {os.path.basename(filepath)}")
        self._status_bar.showMessage(f"{self._reader.row_count} satır yüklendi.")
        self._update_preview()

    def _on_filter_changed(self):
        firma = self._filter_panel.firma()
        kat = self._filter_panel.kat()
        mahal = self._filter_panel.mahal()
        search = self._filter_panel.search()
        only_errors = self._filter_panel.only_errors()
        self._data_table.apply_filter(firma, kat, mahal, search, only_errors)
        self._update_selection_label()
        self._update_preview()

    def _on_selection_changed(self):
        self._update_selection_label()
        self._update_preview()

    def _update_selection_label(self):
        selected = self._data_table.selected_count()
        total = self._data_table.visible_count()
        self._lbl_selection.setText(f"Seçili: {selected} / Toplam: {total}")

    def _update_preview(self):
        selected_rows = self._data_table.selected_rows()[:5]
        self._preview.update_previews(selected_rows, OUTPUT_DIR)

    def _on_generate(self):
        rows = self._data_table.selected_rows()
        if not rows:
            QMessageBox.information(self, "Bilgi", "Üretilecek satır seçilmedi.")
            return

        os.makedirs(OUTPUT_DIR, exist_ok=True)
        if not os.access(OUTPUT_DIR, os.W_OK):
            QMessageBox.critical(self, "Hata", f"Çıktı klasörüne yazma izni yok:\n{OUTPUT_DIR}")
            return

        self._set_buttons_enabled(False)
        self._progress_bar.setMaximum(len(rows))
        self._progress_bar.setValue(0)
        self._lbl_progress.setText(f"0 / {len(rows)}")
        self._errors = []
        self._log_panel.clear()
        self._tabs.setTabText(1, "Hata Günlüğü")

        self._worker = GeneratorWorker(rows, OUTPUT_DIR)
        self._worker.progress.connect(self._on_worker_progress)
        self._worker.error_occurred.connect(self._on_worker_error)
        self._worker.finished.connect(self._on_worker_finished)
        self._worker.start()
        self._status_bar.showMessage("Üretim başladı...")

    def _on_worker_progress(self, completed: int, total: int):
        self._progress_bar.setValue(completed)
        self._lbl_progress.setText(f"{completed} / {total}")

    def _on_worker_error(self, msg: str):
        self._errors.append(msg)
        self._log_panel.append_error(msg)
        count = len(self._errors)
        self._tabs.setTabText(1, f"Hata Günlüğü ⚠ {count}")

    def _on_worker_finished(self, errors: list):
        self._set_buttons_enabled(True)
        self._update_preview()
        count = self._progress_bar.maximum()
        err_count = len(errors)
        self._status_bar.showMessage(
            f"Üretim tamamlandı. {count - err_count} etiket üretildi, {err_count} hata."
        )

    def _on_print(self):
        rows = self._data_table.selected_rows()
        if not rows:
            QMessageBox.information(self, "Bilgi", "Yazdırılacak satır seçilmedi.")
            return

        error_rows = [r for r in rows if r.get("_error")]
        if error_rows:
            dlg = ErrorDialog(error_rows, self)
            result = dlg.exec()
            if result == 0:
                return
            rows = [r for r in rows if not r.get("_error")]

        missing = []
        for r in rows:
            barkod = r.get("BarkodNo", "").replace("/", "_")
            if not os.path.isfile(os.path.join(OUTPUT_DIR, f"{barkod}.png")):
                missing.append(r)

        if missing:
            reply = QMessageBox.question(
                self,
                "Eksik Etiketler",
                f"{len(missing)} etiket henüz üretilmemiş. Şimdi üretilsin mi?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if reply == QMessageBox.StandardButton.No:
                return
            self._on_generate()
            return

        self._status_bar.showMessage(f"{len(rows)} etiket yazıcıya gönderiliyor...")
        manager = PrintManager(self)
        manager.print_labels(rows, OUTPUT_DIR)

    def _on_open_output(self):
        from PyQt6.QtGui import QDesktopServices
        from PyQt6.QtCore import QUrl
        os.makedirs(OUTPUT_DIR, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(OUTPUT_DIR))

    def _set_buttons_enabled(self, enabled: bool):
        self._btn_generate.setEnabled(enabled)
        self._btn_print.setEnabled(enabled)
        self._btn_open.setEnabled(enabled)
        self._btn_reload.setEnabled(enabled)