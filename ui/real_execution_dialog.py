"""
RealExecutionDialog — after the wizard collects answers, this dialog actually
runs the real stage (subprocess/docker/ssh calls inside PipelineEngine) and
streams live output, clearly labelled as REAL so it's never confused with
the simulation view.
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QProgressBar, QFrame
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal

from core.pipeline_engine import PipelineEngine, StageStatus
from ui.log_console import LogConsole
from utils.styles import COLORS


class RealExecutionWorker(QThread):
    log_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int)
    finished_signal = pyqtSignal(object)

    def __init__(self, engine: PipelineEngine, stage_def: dict):
        super().__init__()
        self.engine = engine
        self.stage_def = stage_def

    def run(self):
        result = self.engine.run_real_stage(
            self.stage_def,
            on_log=lambda msg: self.log_signal.emit(msg),
            on_progress=lambda pct: self.progress_signal.emit(pct),
        )
        self.finished_signal.emit(result)


class RealExecutionDialog(QDialog):

    finished_real = pyqtSignal(object)  # StageResult

    def __init__(self, engine: PipelineEngine, stage_def: dict, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.stage_def = stage_def
        self.worker = None
        self.result = None

        self.setWindowTitle(f"⚡ REAL EXECUTION — {stage_def['name']}")
        self.setMinimumSize(620, 520)
        self.setModal(True)
        self._build_ui()
        self._start()

    def showEvent(self, event):
        super().showEvent(event)
        self.raise_()
        self.activateWindow()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(12)

        banner = QFrame()
        banner.setStyleSheet(
            f"background-color: rgba(249, 115, 22, 0.15); border: 1px solid {COLORS['orange']}; border-radius: 8px;"
        )
        b_layout = QHBoxLayout(banner)
        b_label = QLabel(f"⚡ LIVE — Executing real commands for {self.stage_def['name']} on this machine")
        b_label.setStyleSheet(f"color: {COLORS['orange']}; font-weight: 700; font-size: 12px;")
        b_layout.addWidget(b_label)
        layout.addWidget(banner)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setFormat("Executing... %p%")
        layout.addWidget(self.progress_bar)

        self.log_console = LogConsole()
        layout.addWidget(self.log_console, stretch=1)

        self.status_lbl = QLabel("Running...")
        self.status_lbl.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px;")
        layout.addWidget(self.status_lbl)

        btn_row = QHBoxLayout()
        btn_row.addStretch()
        self.btn_close = QPushButton("Close")
        self.btn_close.setEnabled(False)
        self.btn_close.setObjectName("primaryBtn")
        self.btn_close.clicked.connect(self.accept)
        btn_row.addWidget(self.btn_close)
        layout.addLayout(btn_row)

    def _start(self):
        self.log_console.append_stage_header(f"REAL: {self.stage_def['name']}", self.stage_def["subtitle"])
        self.worker = RealExecutionWorker(self.engine, self.stage_def)
        self.worker.log_signal.connect(lambda m: self.log_console.append_log(m))
        self.worker.progress_signal.connect(self.progress_bar.setValue)
        self.worker.finished_signal.connect(self._on_finished)
        self.worker.start()

    def _on_finished(self, result):
        self.result = result
        self.btn_close.setEnabled(True)
        if result.status == StageStatus.SUCCESS:
            self.status_lbl.setText(f"✅ Completed in {result.duration:.1f}s")
            self.status_lbl.setStyleSheet(f"color: {COLORS['green']}; font-size: 12px; font-weight: 600;")
        else:
            self.status_lbl.setText(f"❌ Failed: {result.error}")
            self.status_lbl.setStyleSheet(f"color: {COLORS['red']}; font-size: 12px; font-weight: 600;")
        self.finished_real.emit(result)

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.worker.terminate()
            self.worker.wait()
        super().closeEvent(event)
