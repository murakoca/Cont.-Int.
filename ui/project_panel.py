"""
ProjectPanel — lets the user pick their Python project folder and shows
auto-detected language/framework/build-tool info before the pipeline starts.
"""

import os

from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QLineEdit,
    QFrame, QFileDialog, QGridLayout, QMessageBox
)
from PyQt5.QtCore import Qt, pyqtSignal

from core.pipeline_engine import PipelineEngine
from utils.styles import COLORS


class InfoChip(QFrame):
    def __init__(self, label: str, value_text: str = "—", parent=None):
        super().__init__(parent)
        self.setStyleSheet(
            f"background-color: {COLORS['bg_panel']}; border-radius: 8px; "
            f"border: 1px solid {COLORS['border']};"
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 6, 10, 6)
        layout.setSpacing(0)

        lbl = QLabel(label.upper())
        lbl.setStyleSheet(f"color: {COLORS['text_dim']}; font-size: 9px; font-weight: 700; letter-spacing: 0.5px;")
        layout.addWidget(lbl)

        self.value_lbl = QLabel(value_text)
        self.value_lbl.setStyleSheet(f"color: {COLORS['cyan']}; font-size: 13px; font-weight: 700;")
        self.value_lbl.setWordWrap(True)
        layout.addWidget(self.value_lbl)

    def set_value(self, text: str):
        self.value_lbl.setText(text)


class ProjectPanel(QWidget):

    project_loaded = pyqtSignal(str)  # path

    def __init__(self, engine: PipelineEngine, parent=None):
        super().__init__(parent)
        self.engine = engine
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        row = QHBoxLayout()
        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("Path to your Python project folder...")
        self.path_edit.returnPressed.connect(self._analyze)
        row.addWidget(self.path_edit, stretch=1)

        browse_btn = QPushButton("📁 Browse")
        browse_btn.clicked.connect(self._browse)
        row.addWidget(browse_btn)

        load_btn = QPushButton("🔍 Analyze")
        load_btn.setObjectName("primaryBtn")
        load_btn.clicked.connect(self._analyze)
        row.addWidget(load_btn)

        layout.addLayout(row)

        # Inline feedback message — always shows SOMETHING (success or error)
        # right after Analyze is clicked, instead of relying only on the chip
        # values quietly changing (easy to miss at a glance).
        self.feedback_lbl = QLabel("")
        self.feedback_lbl.setWordWrap(True)
        self.feedback_lbl.setStyleSheet(f"color: {COLORS['text_dim']}; font-size: 11px;")
        layout.addWidget(self.feedback_lbl)

        # Info chips grid
        grid = QGridLayout()
        grid.setSpacing(8)
        self.chip_language = InfoChip("Language")
        self.chip_framework = InfoChip("Framework")
        self.chip_build = InfoChip("Build Tool")
        self.chip_test = InfoChip("Test Framework")
        self.chip_docker = InfoChip("Docker")
        self.chip_files = InfoChip("Files Found")

        grid.addWidget(self.chip_language, 0, 0)
        grid.addWidget(self.chip_framework, 0, 1)
        grid.addWidget(self.chip_build, 0, 2)
        grid.addWidget(self.chip_test, 1, 0)
        grid.addWidget(self.chip_docker, 1, 1)
        grid.addWidget(self.chip_files, 1, 2)

        layout.addLayout(grid)

    def _browse(self):
        path = QFileDialog.getExistingDirectory(self, "Select your Python project folder")
        if path:
            self.path_edit.setText(path)
            self._analyze()
        # If the user cancels the browse dialog, path is "" — deliberately do
        # nothing here, that's a genuine no-op, not a bug.

    def _set_feedback(self, text: str, ok: bool):
        color = COLORS["green"] if ok else COLORS["red"]
        self.feedback_lbl.setText(text)
        self.feedback_lbl.setStyleSheet(f"color: {color}; font-size: 11px; font-weight: 600;")

    def _analyze(self):
        path = self.path_edit.text().strip()

        if not path:
            self._set_feedback("⚠ Önce bir klasör yolu yazın veya 'Browse' ile seçin.", ok=False)
            QMessageBox.warning(self, "Klasör seçilmedi", "Lütfen önce 'Browse' ile bir proje klasörü seçin ya da yolunu yazın.")
            return

        if not os.path.exists(path):
            self._set_feedback(f"❌ Bu yol bulunamadı: {path}", ok=False)
            QMessageBox.warning(self, "Yol bulunamadı", f"Bu klasör bulunamadı:\n{path}\n\nYazım hatası olabilir mi?")
            return

        if not os.path.isdir(path):
            self._set_feedback("❌ Bu bir klasör değil, bir dosya.", ok=False)
            QMessageBox.warning(self, "Klasör değil", f"Bu bir dosya, klasör değil:\n{path}")
            return

        self.engine.config.project_path = path
        info = self.engine.detect_project_info()
        self.chip_language.set_value(info["language"])
        self.chip_framework.set_value(info["framework"])
        self.chip_build.set_value(info["build_tool"])
        self.chip_test.set_value(info["test_framework"])
        self.chip_docker.set_value(info["has_docker"])
        self.chip_files.set_value(info["files_count"])

        if info["files_count"] == "0":
            self._set_feedback("⚠ Klasör boş görünüyor — yine de devam edebilirsiniz.", ok=False)
        else:
            self._set_feedback(f"✅ Analiz tamam — {info['files_count']} dosya bulundu. 'Start Pipeline' artık aktif.", ok=True)

        self.project_loaded.emit(path)
