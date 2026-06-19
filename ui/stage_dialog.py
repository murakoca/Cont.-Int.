"""
StageDialog — the heart of the UX flow. For every stage this dialog:
  1) Explains what the stage does (description + what's about to happen)
  2) Runs the SIMULATION first, streaming step-by-step output
  3) Once simulation finishes, asks the user: "Run this for real now?"
  4) If yes -> emits a signal so MainWindow opens the RealConfigWizard
  5) If no  -> stage is marked simulated-only, pipeline continues
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QProgressBar,
    QFrame, QSizePolicy, QWidget
)
from PyQt5.QtCore import Qt, QThread, pyqtSignal, QTimer
from PyQt5.QtGui import QFont

from core.pipeline_engine import PipelineEngine, StageStatus
from ui.log_console import LogConsole
from utils.styles import COLORS


class SimulationWorker(QThread):
    log_signal = pyqtSignal(str)
    progress_signal = pyqtSignal(int)
    finished_signal = pyqtSignal(object)

    def __init__(self, engine: PipelineEngine, stage_def: dict):
        super().__init__()
        self.engine = engine
        self.stage_def = stage_def

    def run(self):
        result = self.engine.run_simulation_stage(
            self.stage_def,
            on_log=lambda msg: self.log_signal.emit(msg),
            on_progress=lambda pct: self.progress_signal.emit(pct),
        )
        self.finished_signal.emit(result)


class StageDialog(QDialog):
    """Modal dialog presented when the pipeline reaches a new stage."""

    # Emitted when user confirms they want the REAL run for this stage
    request_real_run = pyqtSignal(str)   # stage_id
    # Emitted when user chooses to skip real run (simulation-only continue)
    skip_real_run = pyqtSignal(str)      # stage_id
    # Emitted to abort the whole pipeline
    abort_pipeline = pyqtSignal()

    def __init__(self, engine: PipelineEngine, stage_def: dict, stage_index: int, total_stages: int, parent=None):
        super().__init__(parent)
        self.engine = engine
        self.stage_def = stage_def
        self.stage_index = stage_index
        self.total_stages = total_stages
        self.worker = None
        self.simulation_done = False

        self.setWindowTitle(f"Stage {stage_index + 1}/{total_stages}: {stage_def['name']}")
        self.setMinimumSize(640, 560)
        self.setModal(True)
        self._build_ui()
        QTimer.singleShot(300, self._start_simulation)

    def showEvent(self, event):
        # Defensive: on some window managers a freshly-created dialog can
        # appear behind its parent. Force it to the foreground every time
        # it's shown so it's never mistaken for "nothing happened".
        super().showEvent(event)
        self.raise_()
        self.activateWindow()

    # ---------------------------------------------------------- UI build
    def _build_ui(self):
        color = self.stage_def["color"]
        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.setContentsMargins(24, 22, 24, 22)

        # Header
        header = QHBoxLayout()
        badge = QLabel(self.stage_def["icon"])
        badge.setFixedSize(54, 54)
        badge.setAlignment(Qt.AlignCenter)
        badge.setStyleSheet(
            f"background-color: {COLORS['bg_card']}; border: 3px solid {color}; "
            f"border-radius: 27px; font-size: 22px; color: {color};"
        )
        header.addWidget(badge)

        title_box = QVBoxLayout()
        title_box.setSpacing(2)
        step_lbl = QLabel(f"STEP {self.stage_index + 1} OF {self.total_stages}")
        step_lbl.setStyleSheet(f"color: {COLORS['text_dim']}; font-size: 10px; font-weight: 700; letter-spacing: 1px;")
        title_box.addWidget(step_lbl)

        name_lbl = QLabel(f"{self.stage_def['name']} — {self.stage_def['subtitle']}")
        name_lbl.setStyleSheet(f"color: {color}; font-size: 19px; font-weight: 800;")
        title_box.addWidget(name_lbl)
        header.addLayout(title_box)
        header.addStretch()
        layout.addLayout(header)

        # Description card
        desc_frame = QFrame()
        desc_frame.setStyleSheet(
            f"background-color: {COLORS['bg_panel']}; border-radius: 10px; "
            f"border-left: 3px solid {color};"
        )
        desc_layout = QVBoxLayout(desc_frame)
        desc_label = QLabel(f"💡  {self.stage_def['description']}")
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 13px; padding: 4px;")
        desc_layout.addWidget(desc_label)
        layout.addWidget(desc_frame)

        # Simulation status row
        self.sim_status_lbl = QLabel("🔄  Running simulation — watch each step below...")
        self.sim_status_lbl.setStyleSheet(f"color: {COLORS['cyan']}; font-size: 12px; font-weight: 600;")
        layout.addWidget(self.sim_status_lbl)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("Simulating... %p%")
        layout.addWidget(self.progress_bar)

        # Log console (simulation output)
        self.log_console = LogConsole()
        layout.addWidget(self.log_console, stretch=1)

        # Decision panel (hidden until simulation completes)
        self.decision_frame = QFrame()
        self.decision_frame.setStyleSheet(
            f"background-color: {COLORS['bg_card']}; border-radius: 10px; "
            f"border: 1px solid {COLORS['border_light']};"
        )
        decision_layout = QVBoxLayout(self.decision_frame)
        decision_layout.setSpacing(10)

        question_lbl = QLabel("❓  Simulation finished. Do you want to actually run this stage for real now?")
        question_lbl.setWordWrap(True)
        question_lbl.setStyleSheet(f"color: {COLORS['text_primary']}; font-size: 14px; font-weight: 600;")
        decision_layout.addWidget(question_lbl)

        hint_lbl = QLabel(
            "Real mode will execute actual commands on this machine (git, build tools, "
            "Docker, SSH deploy, etc.) depending on the next configuration step you choose."
        )
        hint_lbl.setWordWrap(True)
        hint_lbl.setStyleSheet(f"color: {COLORS['text_dim']}; font-size: 11px;")
        decision_layout.addWidget(hint_lbl)

        btn_row = QHBoxLayout()
        self.btn_skip = QPushButton("⏭  No — Simulation Only, Continue")
        self.btn_skip.setObjectName("dangerBtn")
        self.btn_skip.clicked.connect(self._on_skip_real)

        self.btn_real = QPushButton("⚡  Yes — Run This For Real")
        self.btn_real.setObjectName("successBtn")
        self.btn_real.clicked.connect(self._on_request_real)

        btn_row.addWidget(self.btn_skip)
        btn_row.addWidget(self.btn_real)
        decision_layout.addLayout(btn_row)

        self.decision_frame.setVisible(False)
        layout.addWidget(self.decision_frame)

        # Abort row (always visible, small)
        abort_row = QHBoxLayout()
        abort_row.addStretch()
        self.btn_abort = QPushButton("✕ Abort Pipeline")
        self.btn_abort.setFixedWidth(140)
        self.btn_abort.setStyleSheet(f"color: {COLORS['text_dim']}; border: none; font-size: 11px;")
        self.btn_abort.clicked.connect(self._on_abort)
        abort_row.addWidget(self.btn_abort)
        layout.addLayout(abort_row)

    # ---------------------------------------------------------- logic
    def _start_simulation(self):
        self.log_console.append_stage_header(self.stage_def["name"], self.stage_def["subtitle"])
        self.worker = SimulationWorker(self.engine, self.stage_def)
        self.worker.log_signal.connect(lambda m: self.log_console.append_log(m))
        self.worker.progress_signal.connect(self.progress_bar.setValue)
        self.worker.finished_signal.connect(self._on_simulation_finished)
        self.worker.start()

    def _on_simulation_finished(self, result):
        self.simulation_done = True
        self.progress_bar.setFormat("Simulation complete — 100%")
        if result.status == StageStatus.SUCCESS:
            self.sim_status_lbl.setText("✅  Simulation completed successfully")
            self.sim_status_lbl.setStyleSheet(f"color: {COLORS['green']}; font-size: 12px; font-weight: 600;")
        else:
            self.sim_status_lbl.setText(f"❌  Simulation reported an issue: {result.error}")
            self.sim_status_lbl.setStyleSheet(f"color: {COLORS['red']}; font-size: 12px; font-weight: 600;")

        self.decision_frame.setVisible(True)

    def _on_skip_real(self):
        self.skip_real_run.emit(self.stage_def["id"])
        self.accept()

    def _on_request_real(self):
        self.request_real_run.emit(self.stage_def["id"])
        self.accept()

    def _on_abort(self):
        self.abort_pipeline.emit()
        self.reject()

    def closeEvent(self, event):
        if self.worker and self.worker.isRunning():
            self.engine.stop()
            self.worker.terminate()
            self.worker.wait()
        super().closeEvent(event)
