"""
RealConfigWizard — when the user says "yes, run for real", this wizard asks
the exact questions needed for THAT specific stage (different stages need
different inputs), explains what each choice will do, then hands a filled-in
PipelineConfig back to the caller before real execution starts.
"""

from PyQt5.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QRadioButton,
    QButtonGroup, QLineEdit, QFrame, QFileDialog, QCheckBox, QWidget,
    QStackedWidget, QFormLayout
)
from PyQt5.QtCore import Qt, pyqtSignal

from core.pipeline_engine import PipelineConfig, RunMode
from utils.styles import COLORS


class ChoiceCard(QFrame):
    """A clickable card representing one option, with a live explanation."""

    selected = pyqtSignal(str)

    def __init__(self, key: str, title: str, explanation: str, icon: str = "•", parent=None):
        super().__init__(parent)
        self.key = key
        self.setCursor(Qt.PointingHandCursor)
        self.is_selected = False
        self.setObjectName("choiceCard")
        self._base_style = (
            f"QFrame#choiceCard {{ background-color: {COLORS['bg_panel']}; "
            f"border: 1px solid {COLORS['border']}; border-radius: 10px; }}"
        )
        self._selected_style = (
            f"QFrame#choiceCard {{ background-color: {COLORS['bg_card_hover']}; "
            f"border: 2px solid {COLORS['cyan']}; border-radius: 10px; }}"
        )
        self.setStyleSheet(self._base_style)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(14, 10, 14, 10)

        icon_lbl = QLabel(icon)
        icon_lbl.setFixedWidth(30)
        icon_lbl.setStyleSheet("font-size: 18px;")
        layout.addWidget(icon_lbl)

        text_box = QVBoxLayout()
        text_box.setSpacing(2)
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet(f"color: {COLORS['text_primary']}; font-weight: 700; font-size: 13px;")
        text_box.addWidget(title_lbl)

        exp_lbl = QLabel(explanation)
        exp_lbl.setWordWrap(True)
        exp_lbl.setStyleSheet(f"color: {COLORS['text_dim']}; font-size: 11px;")
        text_box.addWidget(exp_lbl)

        layout.addLayout(text_box, stretch=1)

    def set_selected(self, val: bool):
        self.is_selected = val
        self.setStyleSheet(self._selected_style if val else self._base_style)

    def mousePressEvent(self, event):
        self.selected.emit(self.key)
        super().mousePressEvent(event)


class WizardStep(QWidget):
    """One screen of the wizard: a question + a set of ChoiceCards."""

    answered = pyqtSignal(str, str)  # field_name, value

    def __init__(self, field_name: str, question: str, options: list, parent=None):
        """
        options: list of dicts: {key, title, explanation, icon}
        """
        super().__init__(parent)
        self.field_name = field_name
        self.cards = []
        self.selected_key = None

        layout = QVBoxLayout(self)
        layout.setSpacing(10)

        q_lbl = QLabel(question)
        q_lbl.setWordWrap(True)
        q_lbl.setStyleSheet(f"color: {COLORS['text_primary']}; font-size: 15px; font-weight: 700;")
        layout.addWidget(q_lbl)

        for opt in options:
            card = ChoiceCard(opt["key"], opt["title"], opt["explanation"], opt.get("icon", "•"))
            card.selected.connect(self._on_card_selected)
            self.cards.append(card)
            layout.addWidget(card)

        layout.addStretch()

    def _on_card_selected(self, key):
        self.selected_key = key
        for card in self.cards:
            card.set_selected(card.key == key)
        self.answered.emit(self.field_name, key)


class TextInputStep(QWidget):
    """A wizard screen collecting free-text fields (e.g. SSH host, token)."""

    def __init__(self, title: str, fields: list, parent=None):
        """fields: list of (field_name, label, placeholder, is_password)"""
        super().__init__(parent)
        self.inputs = {}

        layout = QVBoxLayout(self)
        layout.setSpacing(12)

        title_lbl = QLabel(title)
        title_lbl.setWordWrap(True)
        title_lbl.setStyleSheet(f"color: {COLORS['text_primary']}; font-size: 15px; font-weight: 700;")
        layout.addWidget(title_lbl)

        form = QFormLayout()
        form.setSpacing(10)
        for field_name, label, placeholder, is_password in fields:
            edit = QLineEdit()
            edit.setPlaceholderText(placeholder)
            if is_password:
                edit.setEchoMode(QLineEdit.Password)
            self.inputs[field_name] = edit
            lbl = QLabel(label)
            lbl.setStyleSheet(f"color: {COLORS['text_secondary']}; font-size: 12px;")
            form.addRow(lbl, edit)
        layout.addLayout(form)
        layout.addStretch()

    def values(self):
        return {k: v.text() for k, v in self.inputs.items()}


class RealConfigWizard(QDialog):
    """
    Multi-step wizard tailored to the stage being run for real.
    Emits `config_ready` with a populated PipelineConfig when the user
    finishes, or `cancelled` if they back out.
    """

    config_ready = pyqtSignal(object)   # PipelineConfig
    cancelled = pyqtSignal()

    def __init__(self, stage_id: str, base_config: PipelineConfig, parent=None):
        super().__init__(parent)
        self.stage_id = stage_id
        self.config = base_config
        self.config.run_mode = RunMode.REAL
        self.steps = []
        self.current_step_index = 0

        self.setWindowTitle("Configure Real Execution")
        self.setMinimumSize(560, 520)
        self.setModal(True)
        self._build_steps_for_stage()
        self._build_ui()

    def showEvent(self, event):
        super().showEvent(event)
        self.raise_()
        self.activateWindow()

    # ---------------------------------------------------- step factory
    def _build_steps_for_stage(self):
        """Define the question sequence depending on which stage is being run for real."""

        if self.stage_id == "build":
            self.steps = [
                WizardStep(
                    "build_executor", "Where should the BUILD actually run?",
                    [
                        {"key": "local", "icon": "💻", "title": "Local machine (this computer)",
                         "explanation": "Runs pip/npm/maven/go build directly via subprocess on this machine. Fastest, no extra setup."},
                        {"key": "docker", "icon": "🐳", "title": "Inside a Docker container",
                         "explanation": "Builds inside an isolated container for a clean, reproducible environment. Requires Docker installed."},
                    ]
                )
            ]

        elif self.stage_id == "test":
            self.steps = [
                WizardStep(
                    "test_executor", "Which test runner should execute your tests?",
                    [
                        {"key": "auto", "icon": "🤖", "title": "Auto-detect (recommended)",
                         "explanation": "Detects pytest / jest / JUnit / go test automatically based on your project files."},
                        {"key": "pytest", "icon": "🐍", "title": "Force pytest",
                         "explanation": "Runs `python -m pytest -v` directly regardless of detection."},
                        {"key": "custom", "icon": "⚙️", "title": "Custom command",
                         "explanation": "You provide the exact test command to run."},
                    ]
                )
            ]

        elif self.stage_id == "quality":
            self.steps = [
                WizardStep(
                    "quality_tool", "Which quality/security tool should scan the code?",
                    [
                        {"key": "local_linters", "icon": "🧹", "title": "Local linters (flake8 + pylint)",
                         "explanation": "Runs lightweight, free linters already on this machine. No external service needed."},
                        {"key": "sonarqube", "icon": "🛡️", "title": "SonarQube server",
                         "explanation": "Sends code to a real SonarQube server for a full quality-gate report. You'll need its URL and a token."},
                    ]
                )
            ]
            self.sonarqube_step = TextInputStep(
                "SonarQube connection details",
                [
                    ("sonarqube_url", "Server URL", "http://localhost:9000", False),
                    ("sonarqube_token", "Auth Token", "squ_xxxxxxxxxxxx", True),
                ]
            )

        elif self.stage_id == "package":
            self.steps = [
                WizardStep(
                    "package_type", "How should the artifact be packaged?",
                    [
                        {"key": "docker", "icon": "🐳", "title": "Docker image",
                         "explanation": "Builds a real Docker image from your Dockerfile (or auto-generates a minimal one). Requires Docker."},
                        {"key": "archive", "icon": "📦", "title": "Plain archive / wheel",
                         "explanation": "Creates a distributable package (e.g. Python wheel/sdist) without Docker."},
                    ]
                )
            ]
            self.docker_step = TextInputStep(
                "Docker image details",
                [
                    ("image_name", "Image name:tag", "myapp:latest", False),
                    ("registry_url", "Registry URL (optional, e.g. docker.io/yourname)", "leave empty to skip push", False),
                ]
            )

        elif self.stage_id == "deploy":
            self.steps = [
                WizardStep(
                    "deploy_target", "Where should this be deployed for real?",
                    [
                        {"key": "local", "icon": "💻", "title": "Local machine",
                         "explanation": "Runs/restarts the app or container directly on this computer."},
                        {"key": "docker", "icon": "🐳", "title": "Docker Compose",
                         "explanation": "Runs `docker-compose up -d --build` using a docker-compose.yml in your project."},
                        {"key": "ssh", "icon": "🔐", "title": "Remote server via SSH",
                         "explanation": "Connects to a remote Linux server you specify and deploys there."},
                        {"key": "kubernetes", "icon": "☸️", "title": "Kubernetes cluster",
                         "explanation": "Applies manifests from a k8s/ folder using kubectl against your configured cluster."},
                    ]
                )
            ]
            self.ssh_step = TextInputStep(
                "SSH server details",
                [
                    ("ssh_host", "Host / IP", "203.0.113.10", False),
                    ("ssh_user", "Username", "ubuntu", False),
                    ("ssh_key_path", "Path to SSH private key (optional)", "/home/user/.ssh/id_rsa", False),
                ]
            )

        elif self.stage_id in ("code", "integrate"):
            self.steps = [
                WizardStep(
                    "git_remote", "These steps use Git. Confirm Git is available for real execution.",
                    [
                        {"key": "confirm", "icon": "✅", "title": "Yes, run real git commands here",
                         "explanation": "Runs `git status`, `git log`, `git branch` etc. directly against your project folder."},
                    ]
                )
            ]

        elif self.stage_id == "monitor":
            self.steps = [
                WizardStep(
                    "monitor_scope", "What should real monitoring check?",
                    [
                        {"key": "system", "icon": "📊", "title": "System metrics (CPU / RAM / Disk)",
                         "explanation": "Reads live CPU, memory, and disk usage from this machine using psutil."},
                        {"key": "container", "icon": "🐳", "title": "System metrics + Docker container health",
                         "explanation": "Adds `docker ps` health/status of your running containers on top of system metrics."},
                    ]
                )
            ]

        else:
            self.steps = []

    # ---------------------------------------------------- UI scaffold
    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(16)

        header = QLabel(f"⚡ Real Execution Setup — {self.stage_id.upper()} Stage")
        header.setStyleSheet(f"color: {COLORS['cyan']}; font-size: 17px; font-weight: 800;")
        layout.addWidget(header)

        self.stack = QStackedWidget()
        self._all_pages = []

        for step in self.steps:
            step.answered.connect(self._on_answered)
            self._all_pages.append(("wizard_step", step))
            self.stack.addWidget(step)

        # Conditionally-appended follow-up text pages are inserted dynamically
        layout.addWidget(self.stack, stretch=1)

        nav_row = QHBoxLayout()
        self.btn_back = QPushButton("← Back")
        self.btn_back.clicked.connect(self._go_back)
        self.btn_back.setEnabled(False)

        self.btn_cancel = QPushButton("Cancel")
        self.btn_cancel.setObjectName("dangerBtn")
        self.btn_cancel.clicked.connect(self._on_cancel)

        self.btn_next = QPushButton("Next →")
        self.btn_next.setObjectName("primaryBtn")
        self.btn_next.clicked.connect(self._go_next)
        self.btn_next.setEnabled(False)

        nav_row.addWidget(self.btn_back)
        nav_row.addWidget(self.btn_cancel)
        nav_row.addStretch()
        nav_row.addWidget(self.btn_next)
        layout.addLayout(nav_row)

        self._refresh_next_enabled()

    def _on_answered(self, field_name, value):
        setattr(self.config, field_name, value)
        self._refresh_next_enabled()

        # Inject follow-up text-input pages depending on the answer
        if field_name == "quality_tool" and value == "sonarqube":
            if not hasattr(self, "_sonar_injected"):
                self.stack.addWidget(self.sonarqube_step)
                self._sonar_injected = True
        if field_name == "package_type" and value == "docker":
            if not hasattr(self, "_docker_injected"):
                self.stack.addWidget(self.docker_step)
                self._docker_injected = True
        if field_name == "deploy_target" and value == "ssh":
            if not hasattr(self, "_ssh_injected"):
                self.stack.addWidget(self.ssh_step)
                self._ssh_injected = True

        # Map simple flags
        if field_name == "package_type":
            self.config.docker_enabled = (value == "docker")
        if field_name == "deploy_target":
            self.config.deploy_target = value
        if field_name == "quality_tool":
            self.config.sonarqube_enabled = (value == "sonarqube")

    def _refresh_next_enabled(self):
        current = self.stack.currentWidget()
        if isinstance(current, WizardStep):
            self.btn_next.setEnabled(current.selected_key is not None)
        else:
            self.btn_next.setEnabled(True)

    def _go_next(self):
        # Capture text-input page values before advancing
        current = self.stack.currentWidget()
        if isinstance(current, TextInputStep):
            for k, v in current.values().items():
                setattr(self.config, k, v)

        if self.stack.currentIndex() < self.stack.count() - 1:
            self.stack.setCurrentIndex(self.stack.currentIndex() + 1)
            self.btn_back.setEnabled(True)
            self._refresh_next_enabled()
            if self.stack.currentIndex() == self.stack.count() - 1:
                self.btn_next.setText("✅ Start Real Execution")
        else:
            self._finish()

    def _go_back(self):
        if self.stack.currentIndex() > 0:
            self.stack.setCurrentIndex(self.stack.currentIndex() - 1)
            self.btn_next.setText("Next →")
            self._refresh_next_enabled()
        self.btn_back.setEnabled(self.stack.currentIndex() > 0)

    def _finish(self):
        self.config_ready.emit(self.config)
        self.accept()

    def _on_cancel(self):
        self.cancelled.emit()
        self.reject()
