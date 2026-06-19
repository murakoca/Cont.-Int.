#!/usr/bin/env python3
"""
CI/CD Pipeline Simulator & Real Runner
DevOps Journey - End-to-End Pipeline Tool
"""

import sys
import os
import traceback
import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from PyQt5.QtWidgets import QApplication, QMessageBox
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QIcon, QFont, QFontDatabase

from ui.main_window import MainWindow
from utils.styles import MAIN_STYLESHEET

ERROR_LOG_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "error_log.txt")


def install_global_exception_handler(app):
    """
    PyQt5's default behavior when a slot (a button click handler, etc.)
    raises an exception is to silently print to stderr — which is INVISIBLE
    if the app was launched by double-clicking instead of from a terminal.
    From the user's point of view this looks exactly like 'I clicked and
    nothing happened'. This hook makes every such error visible as a popup
    AND writes it to error_log.txt next to main.py, instead of vanishing.
    """
    def handle_exception(exc_type, exc_value, exc_tb):
        error_text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with open(ERROR_LOG_PATH, "a", encoding="utf-8") as f:
                f.write(f"\n--- {timestamp} ---\n{error_text}\n")
        except Exception:
            pass  # if we can't even write the log, still try to show the popup below

        try:
            box = QMessageBox()
            box.setIcon(QMessageBox.Critical)
            box.setWindowTitle("Beklenmeyen hata / Unexpected error")
            box.setText(
                "Bir işlem sırasında beklenmeyen bir hata oluştu.\n"
                "Ayrıntılar 'error_log.txt' dosyasına kaydedildi.\n\n"
                f"{exc_type.__name__}: {exc_value}"
            )
            box.setDetailedText(error_text)
            box.exec_()
        except Exception:
            # Last resort: at least print it, in case there IS a console attached
            print(error_text, file=sys.stderr)

    sys.excepthook = handle_exception


def main():
    app = QApplication(sys.argv)
    app.setApplicationName("CI/CD Pipeline Studio")
    app.setOrganizationName("DevOps Journey")
    app.setStyle("Fusion")

    install_global_exception_handler(app)

    # Global dark palette
    from PyQt5.QtGui import QPalette, QColor
    palette = QPalette()
    palette.setColor(QPalette.Window, QColor("#0d0f1a"))
    palette.setColor(QPalette.WindowText, QColor("#e0e6ff"))
    palette.setColor(QPalette.Base, QColor("#131629"))
    palette.setColor(QPalette.AlternateBase, QColor("#1a1f35"))
    palette.setColor(QPalette.ToolTipBase, QColor("#1a1f35"))
    palette.setColor(QPalette.ToolTipText, QColor("#e0e6ff"))
    palette.setColor(QPalette.Text, QColor("#e0e6ff"))
    palette.setColor(QPalette.Button, QColor("#1a1f35"))
    palette.setColor(QPalette.ButtonText, QColor("#e0e6ff"))
    palette.setColor(QPalette.BrightText, QColor("#00f5ff"))
    palette.setColor(QPalette.Link, QColor("#00f5ff"))
    palette.setColor(QPalette.Highlight, QColor("#00f5ff"))
    palette.setColor(QPalette.HighlightedText, QColor("#0d0f1a"))
    app.setPalette(palette)

    # Applied at the QApplication level (not just on MainWindow) so that
    # QDialogs — which are separate top-level windows even when given a
    # parent — also inherit the full dark theme instead of falling back
    # to default Qt styling.
    app.setStyleSheet(MAIN_STYLESHEET)

    window = MainWindow()
    window.show()
    window.raise_()
    window.activateWindow()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
