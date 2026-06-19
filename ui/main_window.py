"""
MainWindow — top-level orchestration.

Flow per stage, exactly as specified:
  1. PipelineFlowView highlights the current stage as RUNNING
  2. StageDialog opens: explains the stage, runs SIMULATION step-by-step,
     then asks "run for real now?"
        - "No"  -> stage marked SUCCESS (simulated), move to next stage
        - "Yes" -> RealConfigWizard opens, asking stage-specific questions
                   (server type, tools, SSH/Docker/K8s/SonarQube details...)
                   -> RealExecutionDialog runs the actual commands live
  3. Repeat until all 8 stages are done, then show a summary report.
"""

from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QScrollArea, QMessageBox, QSplitter, QTextEdit
)
from PyQt5.QtCore import Qt, QTimer
from PyQt5.QtGui import QFont

from core.pipeline_engine import PipelineEngine, PipelineConfig, RunMode, StageStatus, STAGE_DEFINITIONS
from ui.pipeline_flow_view import PipelineFlowView
from ui.project_panel import ProjectPanel
from ui.stage_dialog import StageDialog
from ui.real_config_wizard import RealConfigWizard
from ui.real_execution_dialog import RealExecutionDialog
from ui.log_console import LogConsole
from utils.styles import MAIN_STYLESHEET, COLORS


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.engine = PipelineEngine()
        self.current_stage_index = -1
        self.pipeline_running = False
        self.stage_modes = {}   # stage_id -> "simulated" | "real" | "failed"

        self.setWindowTitle("CI/CD Pipeline Studio — DevOps Journey")
        self.resize(1280, 860)
        self.setStyleSheet(MAIN_STYLESHEET)
        self._build_ui()

    # --------------------------------------------------------------- UI
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # ---- Top header bar ----
        header = QFrame()
        header.setFixedHeight(78)
        header.setStyleSheet(
            f"background-color: {COLORS['bg_panel']}; border-bottom: 1px solid {COLORS['border']};"
        )
        h_layout = QHBoxLayout(header)
        h_layout.setContentsMargins(24, 10, 24, 10)

        title_box = QVBoxLayout()
        title_box.setSpacing(0)
        badge_lbl = QLabel("DEVOPS JOURNEY")
        badge_lbl.setStyleSheet(
            f"color: {COLORS['cyan']}; font-size: 10px; font-weight: 800; letter-spacing: 2px;"
        )
        title_box.addWidget(badge_lbl)
        main_title = QLabel("CI / CD Pipeline Studio")
        main_title.setStyleSheet(f"color: {COLORS['text_primary']}; font-size: 22px; font-weight: 800;")
        title_box.addWidget(main_title)
        h_layout.addLayout(title_box)
        h_layout.addStretch()

        subtitle = QLabel("Automate • Integrate • Test • Deploy • Repeat")
        subtitle.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px; font-style: italic;")
        h_layout.addWidget(subtitle)

        main_layout.addWidget(header)

        # ---- Project selection panel ----
        project_frame = QFrame()
        project_frame.setStyleSheet(f"background-color: {COLORS['bg_dark']}; border-bottom: 1px solid {COLORS['border']};")
        project_layout = QVBoxLayout(project_frame)
        project_layout.setContentsMargins(24, 14, 24, 14)
        self.project_panel = ProjectPanel(self.engine)
        self.project_panel.project_loaded.connect(self._on_project_loaded)
        project_layout.addWidget(self.project_panel)
        main_layout.addWidget(project_frame)

        # ---- Pipeline flow visualization ----
        flow_frame = QFrame()
        flow_frame.setStyleSheet(f"background-color: {COLORS['bg_dark']};")
        flow_layout = QVBoxLayout(flow_frame)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setFixedHeight(190)
        self.pipeline_view = PipelineFlowView()
        self.pipeline_view.stage_clicked.connect(self._on_stage_node_clicked)
        scroll.setWidget(self.pipeline_view)
        flow_layout.addWidget(scroll)
        main_layout.addWidget(flow_frame)

        # ---- Controls row ----
        controls = QFrame()
        controls.setStyleSheet(f"background-color: {COLORS['bg_panel']}; border-top: 1px solid {COLORS['border']}; border-bottom: 1px solid {COLORS['border']};")
        c_layout = QHBoxLayout(controls)
        c_layout.setContentsMargins(24, 10, 24, 10)

        self.btn_start = QPushButton("▶  Start Pipeline")
        self.btn_start.setObjectName("primaryBtn")
        self.btn_start.clicked.connect(self._start_pipeline)
        self.btn_start.setEnabled(False)
        self.btn_start.setToolTip("Önce yukarıdan bir proje klasörü seçip 'Analyze' butonuna basın")
        c_layout.addWidget(self.btn_start)

        self.btn_reset = QPushButton("↻  Reset")
        self.btn_reset.clicked.connect(self._reset_pipeline)
        c_layout.addWidget(self.btn_reset)

        c_layout.addStretch()

        self.status_lbl = QLabel("Ready — load a project to begin")
        self.status_lbl.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px;")
        c_layout.addWidget(self.status_lbl)

        main_layout.addWidget(controls)

        # ---- Activity log (overview of decisions made) ----
        log_frame = QFrame()
        log_frame.setStyleSheet(f"background-color: {COLORS['bg_dark']};")
        log_layout = QVBoxLayout(log_frame)
        log_layout.setContentsMargins(24, 14, 24, 14)
        self.overview_log = LogConsole()
        log_layout.addWidget(self.overview_log)
        main_layout.addWidget(log_frame, stretch=1)

        self.overview_log.append_log("👋 Welcome! Load your Python project above, then click Start Pipeline.", "info")
        self.overview_log.append_log("Every stage will simulate first, then ask if you want to run it for real.", "dim")

    # --------------------------------------------------------- handlers
    def _on_project_loaded(self, path):
        self.overview_log.append_log(f"📁 Project loaded: {path}", "success")
        self.status_lbl.setText(f"Project: {path}")
        self.btn_start.setEnabled(True)
        self.btn_start.setToolTip("")

    def _on_stage_node_clicked(self, stage_id):
        stage_def = next(s for s in STAGE_DEFINITIONS if s["id"] == stage_id)
        QMessageBox.information(
            self, stage_def["name"],
            f"{stage_def['icon']}  {stage_def['name']} — {stage_def['subtitle']}\n\n{stage_def['description']}"
        )

    def _start_pipeline(self):
        if not self.engine.config.project_path:
            QMessageBox.warning(self, "No project", "Please load and analyze a project folder first.")
            return

        self.pipeline_view.reset_all()
        self.current_stage_index = -1
        self.pipeline_running = True
        self.stage_modes = {}
        self.btn_start.setEnabled(False)
        self.overview_log.append_log("🚀 Pipeline started", "stage")
        self._advance_to_next_stage()

    def _advance_to_next_stage(self):
        self.current_stage_index += 1

        if self.current_stage_index >= len(STAGE_DEFINITIONS):
            self._pipeline_complete()
            return

        stage_def = STAGE_DEFINITIONS[self.current_stage_index]
        self.pipeline_view.set_stage_status(stage_def["id"], StageStatus.RUNNING)
        if self.current_stage_index > 0:
            self.pipeline_view.activate_connector(self.current_stage_index - 1, True)

        self.status_lbl.setText(f"Stage {self.current_stage_index + 1}/{len(STAGE_DEFINITIONS)}: {stage_def['name']}")

        # Outcome is only RECORDED while the dialog's own modal loop is active.
        # The actual follow-up action is deferred until AFTER dialog.exec_()
        # returns (i.e. the dialog has fully closed), so we never open a new
        # modal dialog from inside another one's still-active event loop.
        outcome = {"type": None, "sid": None}

        dialog = StageDialog(self.engine, stage_def, self.current_stage_index, len(STAGE_DEFINITIONS), self)
        dialog.skip_real_run.connect(lambda sid: outcome.update(type="skip", sid=sid))
        dialog.request_real_run.connect(lambda sid: outcome.update(type="real", sid=sid))
        dialog.abort_pipeline.connect(lambda: outcome.update(type="abort"))
        dialog.exec_()
        # StageDialog has now fully closed — safe to act on its outcome.

        if outcome["type"] == "skip":
            QTimer.singleShot(0, lambda: self._on_stage_simulated_only(outcome["sid"], stage_def))
        elif outcome["type"] == "real":
            QTimer.singleShot(0, lambda: self._on_stage_wants_real(outcome["sid"], stage_def))
        elif outcome["type"] == "abort":
            QTimer.singleShot(0, self._on_pipeline_aborted)

    def _on_stage_simulated_only(self, stage_id, stage_def):
        self.pipeline_view.set_stage_status(stage_id, StageStatus.SUCCESS)
        self.stage_modes[stage_id] = "simulated"
        self.overview_log.append_log(f"✅ {stage_def['name']}: simulation only (no real action taken)", "success")
        QTimer.singleShot(200, self._advance_to_next_stage)

    def _on_stage_wants_real(self, stage_id, stage_def):
        self.overview_log.append_log(f"⚡ {stage_def['name']}: configuring real execution...", "warning")

        outcome = {"type": None, "config": None}

        wizard = RealConfigWizard(stage_id, self.engine.config, self)
        wizard.config_ready.connect(lambda cfg: outcome.update(type="ready", config=cfg))
        wizard.cancelled.connect(lambda: outcome.update(type="cancelled"))
        wizard.exec_()
        # Wizard has now fully closed — safe to act on its outcome.

        if outcome["type"] == "ready":
            QTimer.singleShot(0, lambda: self._on_real_config_ready(outcome["config"], stage_id, stage_def))
        elif outcome["type"] == "cancelled":
            QTimer.singleShot(0, lambda: self._on_real_config_cancelled(stage_id, stage_def))
        else:
            # Wizard window was closed without a definitive answer (e.g. via the
            # window's X button) — treat the same as an explicit cancel so the
            # pipeline never gets stuck waiting on a dialog that no longer exists.
            QTimer.singleShot(0, lambda: self._on_real_config_cancelled(stage_id, stage_def))

    def _on_real_config_ready(self, config, stage_id, stage_def):
        self.engine.set_config(config)
        self.overview_log.append_log(
            f"⚡ {stage_def['name']}: launching REAL execution with chosen configuration", "warning"
        )

        outcome = {"result": None}

        real_dialog = RealExecutionDialog(self.engine, stage_def, self)
        real_dialog.finished_real.connect(lambda result: outcome.update(result=result))
        real_dialog.exec_()
        # RealExecutionDialog has now fully closed — safe to act on its outcome.

        if outcome["result"] is not None:
            QTimer.singleShot(0, lambda: self._on_real_finished(outcome["result"], stage_id, stage_def))
        else:
            # Closed before the worker thread reported back (shouldn't normally
            # happen since Close is disabled until it finishes) — fail safe.
            QTimer.singleShot(0, lambda: self._on_pipeline_aborted())

    def _on_real_finished(self, result, stage_id, stage_def):
        if result.status == StageStatus.SUCCESS:
            self.pipeline_view.set_stage_status(stage_id, StageStatus.SUCCESS)
            self.stage_modes[stage_id] = "real"
            self.overview_log.append_log(f"✅ {stage_def['name']}: REAL execution succeeded ({result.duration:.1f}s)", "success")
        else:
            self.pipeline_view.set_stage_status(stage_id, StageStatus.FAILED)
            self.stage_modes[stage_id] = "failed"
            self.overview_log.append_log(f"❌ {stage_def['name']}: REAL execution failed — {result.error}", "error")
            reply = QMessageBox.question(
                self, "Stage failed",
                f"{stage_def['name']} failed during real execution.\n\nContinue to the next stage anyway?",
                QMessageBox.Yes | QMessageBox.No
            )
            if reply == QMessageBox.No:
                self._on_pipeline_aborted()
                return
        QTimer.singleShot(200, self._advance_to_next_stage)

    def _on_real_config_cancelled(self, stage_id, stage_def):
        self.overview_log.append_log(f"↩ {stage_def['name']}: real execution cancelled, falling back to simulated result", "dim")
        self.pipeline_view.set_stage_status(stage_id, StageStatus.SUCCESS)
        self.stage_modes[stage_id] = "simulated"
        QTimer.singleShot(200, self._advance_to_next_stage)

    def _on_pipeline_aborted(self):
        self.pipeline_running = False
        self.btn_start.setEnabled(True)
        self.status_lbl.setText("Pipeline aborted")
        self.overview_log.append_log("⛔ Pipeline aborted by user", "error")

    def _pipeline_complete(self):
        self.pipeline_running = False
        self.btn_start.setEnabled(True)
        self.status_lbl.setText("🎉 Pipeline complete!")

        real_count = sum(1 for v in self.stage_modes.values() if v == "real")
        sim_count = sum(1 for v in self.stage_modes.values() if v == "simulated")
        fail_count = sum(1 for v in self.stage_modes.values() if v == "failed")

        self.overview_log.append_log("🎉 Pipeline finished — summary:", "stage")
        self.overview_log.append_log(f"   Real stages executed: {real_count}", "success")
        self.overview_log.append_log(f"   Simulated-only stages: {sim_count}", "dim")
        if fail_count:
            self.overview_log.append_log(f"   Failed stages: {fail_count}", "error")

        QMessageBox.information(
            self, "Pipeline Complete",
            f"🎉 All 8 stages completed!\n\n"
            f"⚡ Real executions: {real_count}\n"
            f"🔄 Simulated only: {sim_count}\n"
            f"❌ Failures: {fail_count}"
        )

    def _reset_pipeline(self):
        self.pipeline_view.reset_all()
        self.current_stage_index = -1
        self.pipeline_running = False
        self.stage_modes = {}
        self.btn_start.setEnabled(True)
        self.status_lbl.setText("Ready")
        self.overview_log.append_log("↻ Pipeline reset", "dim")
