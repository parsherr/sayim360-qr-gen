import sys
import os

# Ensure project root is in path
sys.path.insert(0, os.path.dirname(__file__))

from PyQt6.QtWidgets import QApplication
from PyQt6.QtCore import Qt
from ui.main_window import MainWindow


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("QR Etiket Üretici")
    app.setOrganizationName("qr-generator")

    # Load stylesheet if present
    qss_path = os.path.join(os.path.dirname(__file__), "assets", "style.qss")
    if os.path.isfile(qss_path):
        with open(qss_path, encoding="utf-8") as f:
            app.setStyleSheet(f.read())

    window = MainWindow()
    window.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()