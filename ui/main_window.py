import io
import os

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QImage, QPixmap
from PyQt6.QtWidgets import (
    QComboBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from core.qr_generator import generate_qr, generate_qr_svg, validate_url


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("QR Generator")
        self.setMinimumSize(500, 620)
        self._generated: list[tuple[str, object]] = []
        self._build_ui()

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QVBoxLayout(central)

        layout.addWidget(QLabel("URLs (one per line):"))
        self.url_input = QPlainTextEdit()
        self.url_input.setPlaceholderText("https://example.com\nhttps://another.com")
        self.url_input.setMaximumHeight(90)
        layout.addWidget(self.url_input)

        options = QHBoxLayout()
        options.addWidget(QLabel("Size:"))
        self.size_spin = QSpinBox()
        self.size_spin.setRange(5, 30)
        self.size_spin.setValue(10)
        options.addWidget(self.size_spin)
        options.addStretch()
        options.addWidget(QLabel("Format:"))
        self.format_combo = QComboBox()
        self.format_combo.addItems(["PNG", "SVG", "PDF"])
        options.addWidget(self.format_combo)
        layout.addLayout(options)

        btn_row = QHBoxLayout()
        btn_generate = QPushButton("Generate")
        btn_generate.clicked.connect(self._on_generate)
        btn_row.addWidget(btn_generate)
        self.btn_save = QPushButton("Save All")
        self.btn_save.clicked.connect(self._on_save)
        self.btn_save.setEnabled(False)
        btn_row.addWidget(self.btn_save)
        layout.addLayout(btn_row)

        self.status_label = QLabel()
        self.status_label.setWordWrap(True)
        layout.addWidget(self.status_label)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        self.scroll_widget = QWidget()
        self.scroll_layout = QVBoxLayout(self.scroll_widget)
        self.scroll_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        scroll.setWidget(self.scroll_widget)
        layout.addWidget(scroll)

    def _set_status(self, msg: str, error: bool = False):
        color = "red" if error else "green"
        self.status_label.setStyleSheet(f"color: {color};")
        self.status_label.setText(msg)

    def _clear_previews(self):
        while self.scroll_layout.count():
            item = self.scroll_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _on_generate(self):
        self._set_status("")
        text = self.url_input.toPlainText().strip()
        if not text:
            self._set_status("Please enter at least one URL.", error=True)
            return

        urls = [u.strip() for u in text.splitlines() if u.strip()]
        invalid = [u for u in urls if not validate_url(u)]
        if invalid:
            self._set_status("Invalid URLs (must start with http:// or https://):\n" + "\n".join(invalid), error=True)
            return

        size = self.size_spin.value()
        self._generated = []
        self._clear_previews()

        try:
            for url in urls:
                img = generate_qr(url, size)
                self._generated.append((url, img))

                buf = io.BytesIO()
                img.save(buf, format="PNG")
                buf.seek(0)
                qimg = QImage.fromData(buf.read())
                pixmap = QPixmap.fromImage(qimg).scaled(
                    200, 200,
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )

                container = QWidget()
                vbox = QVBoxLayout(container)
                lbl_url = QLabel(url)
                lbl_url.setWordWrap(True)
                lbl_img = QLabel()
                lbl_img.setPixmap(pixmap)
                lbl_img.setAlignment(Qt.AlignmentFlag.AlignCenter)
                vbox.addWidget(lbl_url)
                vbox.addWidget(lbl_img)
                self.scroll_layout.addWidget(container)

            self.btn_save.setEnabled(True)
            self._set_status(f"Generated {len(self._generated)} QR code(s).")
        except Exception as e:
            self._set_status(f"Error generating QR code: {e}", error=True)

    def _on_save(self):
        if not self._generated:
            return

        fmt = self.format_combo.currentText()
        size = self.size_spin.value()

        try:
            if len(self._generated) == 1:
                url, img = self._generated[0]
                ext = fmt.lower()
                path, _ = QFileDialog.getSaveFileName(
                    self, "Save QR Code", f"qr_code.{ext}", f"{fmt} Files (*.{ext})"
                )
                if not path:
                    return
                self._save_one(url, img, path, fmt, size)
                self._set_status(f"Saved to {path}")
            else:
                folder = QFileDialog.getExistingDirectory(self, "Select Save Folder")
                if not folder:
                    return
                for i, (url, img) in enumerate(self._generated):
                    ext = fmt.lower()
                    path = os.path.join(folder, f"qr_{i + 1}.{ext}")
                    self._save_one(url, img, path, fmt, size)
                self._set_status(f"Saved {len(self._generated)} files to {folder}")
        except Exception as e:
            self._set_status(f"Save failed: {e}", error=True)

    def _save_one(self, url: str, img, path: str, fmt: str, size: int):
        if fmt == "SVG":
            svg_data = generate_qr_svg(url, size)
            with open(path, "wb") as f:
                f.write(svg_data)
        elif fmt == "PDF":
            img.convert("RGB").save(path, format="PDF")
        else:
            img.save(path, format="PNG")