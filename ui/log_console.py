"""
LogConsole — terminal-style output widget with colored, timestamped lines.
"""

from PyQt5.QtWidgets import QTextEdit, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton
from PyQt5.QtCore import Qt, QDateTime
from PyQt5.QtGui import QTextCursor, QColor

from utils.styles import COLORS, LOG_CONSOLE_STYLE


class LogConsole(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._build_ui()

    def _build_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        header = QHBoxLayout()
        title = QLabel("📟  PIPELINE CONSOLE")
        title.setStyleSheet(f"color: {COLORS['text_secondary']}; font-weight: 700; font-size: 11px; letter-spacing: 1px;")
        header.addWidget(title)
        header.addStretch()

        clear_btn = QPushButton("Clear")
        clear_btn.setFixedWidth(70)
        clear_btn.setStyleSheet("padding: 4px 10px; font-size: 11px;")
        clear_btn.clicked.connect(self.clear)
        header.addWidget(clear_btn)

        layout.addLayout(header)

        self.text_edit = QTextEdit()
        self.text_edit.setReadOnly(True)
        self.text_edit.setStyleSheet(LOG_CONSOLE_STYLE)
        self.text_edit.setLineWrapMode(QTextEdit.WidgetWidth)
        layout.addWidget(self.text_edit)

    def append_log(self, message: str, level: str = "info"):
        colors = {
            "info": COLORS["text_primary"],
            "success": COLORS["green"],
            "error": COLORS["red"],
            "warning": COLORS["amber"],
            "cmd": COLORS["cyan"],
            "stage": COLORS["purple"],
            "dim": COLORS["text_dim"],
        }
        color = colors.get(level, COLORS["text_primary"])
        timestamp = QDateTime.currentDateTime().toString("HH:mm:ss")

        # Auto-detect level from content if not specified
        if level == "info":
            if message.startswith("$"):
                color = colors["cmd"]
            elif "✅" in message or "PASSED" in message or "successful" in message.lower():
                color = colors["success"]
            elif "❌" in message or "error" in message.lower() or "failed" in message.lower():
                color = colors["error"]
            elif "⚠" in message:
                color = colors["warning"]

        safe_msg = message.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        html = (
            f'<span style="color:{COLORS["text_dim"]}">[{timestamp}]</span> '
            f'<span style="color:{color}">{safe_msg}</span>'
        )
        self.text_edit.append(html)
        self.text_edit.moveCursor(QTextCursor.End)

    def append_stage_header(self, stage_name: str, subtitle: str):
        html = (
            f'<br><span style="color:{COLORS["purple"]}; font-weight:bold; font-size:13px;">'
            f'━━━━━━━━ ▶ {stage_name} — {subtitle} ━━━━━━━━</span>'
        )
        self.text_edit.append(html)
        self.text_edit.moveCursor(QTextCursor.End)

    def clear(self):
        self.text_edit.clear()
