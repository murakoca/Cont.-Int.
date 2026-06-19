"""
PipelineFlowView — horizontal visual representation of the 8 CI/CD stages,
styled after the 'Introduction to CI/CD' infographic: circular icon nodes
connected by arrows, each with a status ring (pending / running / success / failed).
"""

from PyQt5.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QLabel, QFrame, QGraphicsDropShadowEffect
)
from PyQt5.QtCore import Qt, pyqtSignal, QPropertyAnimation, QEasingCurve, pyqtProperty
from PyQt5.QtGui import QColor, QFont, QPainter, QPen, QBrush, QRadialGradient

from core.pipeline_engine import STAGE_DEFINITIONS, StageStatus
from utils.styles import COLORS


class StageNode(QWidget):
    """A single circular stage node with icon, label, and animated status ring."""

    clicked = pyqtSignal(str)

    def __init__(self, stage_def: dict, parent=None):
        super().__init__(parent)
        self.stage_def = stage_def
        self.status = StageStatus.PENDING
        self._pulse = 0.0
        self.setFixedSize(110, 130)
        self.setCursor(Qt.PointingHandCursor)

        self._pulse_anim = QPropertyAnimation(self, b"pulse")
        self._pulse_anim.setDuration(1200)
        self._pulse_anim.setStartValue(0.0)
        self._pulse_anim.setEndValue(1.0)
        self._pulse_anim.setLoopCount(-1)
        self._pulse_anim.setEasingCurve(QEasingCurve.InOutSine)

    def getPulse(self):
        return self._pulse

    def setPulse(self, v):
        self._pulse = v
        self.update()

    pulse = pyqtProperty(float, getPulse, setPulse)

    def set_status(self, status: StageStatus):
        self.status = status
        if status == StageStatus.RUNNING:
            self._pulse_anim.start()
        else:
            self._pulse_anim.stop()
            self._pulse = 0.0
        self.update()

    def mousePressEvent(self, event):
        self.clicked.emit(self.stage_def["id"])
        super().mousePressEvent(event)

    def _status_color(self):
        return {
            StageStatus.PENDING: QColor(COLORS["border_light"]),
            StageStatus.RUNNING: QColor(self.stage_def["color"]),
            StageStatus.SUCCESS: QColor(COLORS["green"]),
            StageStatus.FAILED: QColor(COLORS["red"]),
            StageStatus.SKIPPED: QColor(COLORS["text_dim"]),
            StageStatus.WAITING: QColor(COLORS["amber"]),
        }.get(self.status, QColor(COLORS["border_light"]))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        cx, cy, r = 55, 42, 32
        color = self._status_color()

        # Outer pulse ring when running
        if self.status == StageStatus.RUNNING:
            pulse_r = r + 6 + self._pulse * 10
            alpha = int(150 * (1 - self._pulse))
            pen = QPen(QColor(color.red(), color.green(), color.blue(), alpha))
            pen.setWidth(2)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)
            painter.drawEllipse(int(cx - pulse_r), int(cy - pulse_r), int(pulse_r * 2), int(pulse_r * 2))

        # Glow background
        gradient = QRadialGradient(cx, cy, r + 4)
        glow_color = QColor(color)
        glow_color.setAlpha(60)
        gradient.setColorAt(0, glow_color)
        gradient.setColorAt(1, QColor(0, 0, 0, 0))
        painter.setBrush(QBrush(gradient))
        painter.setPen(Qt.NoPen)
        painter.drawEllipse(cx - r - 8, cy - r - 8, (r + 8) * 2, (r + 8) * 2)

        # Main circle
        painter.setBrush(QBrush(QColor(COLORS["bg_card"])))
        pen = QPen(color)
        pen.setWidth(3)
        painter.setPen(pen)
        painter.drawEllipse(cx - r, cy - r, r * 2, r * 2)

        # Checkmark / icon text
        painter.setPen(QColor(color))
        font = QFont("Segoe UI", 16, QFont.Bold)
        painter.setFont(font)
        icon = "✓" if self.status == StageStatus.SUCCESS else ("✕" if self.status == StageStatus.FAILED else self.stage_def["icon"])
        painter.drawText(cx - r, cy - r, r * 2, r * 2, Qt.AlignCenter, icon)

        # Stage name
        painter.setPen(QColor(COLORS["text_primary"]))
        font2 = QFont("Segoe UI", 9, QFont.Bold)
        painter.setFont(font2)
        painter.drawText(0, cy + r + 6, 110, 16, Qt.AlignCenter, self.stage_def["name"])

        # Subtitle
        painter.setPen(QColor(COLORS["text_secondary"]))
        font3 = QFont("Segoe UI", 7)
        painter.setFont(font3)
        painter.drawText(0, cy + r + 22, 110, 28, Qt.AlignHCenter | Qt.AlignTop | Qt.TextWordWrap, self.stage_def["subtitle"])


class ArrowConnector(QWidget):
    """Animated arrow/line connecting two stage nodes."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(34, 130)
        self.active = False

    def set_active(self, active: bool):
        self.active = active
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        y = 42
        color = QColor(COLORS["cyan"]) if self.active else QColor(COLORS["border_light"])
        pen = QPen(color)
        pen.setWidth(2)
        painter.setPen(pen)
        painter.drawLine(2, y, 24, y)
        # Arrowhead
        painter.setBrush(QBrush(color))
        painter.setPen(Qt.NoPen)
        points = [(24, y - 5), (24, y + 5), (32, y)]
        from PyQt5.QtCore import QPoint
        from PyQt5.QtGui import QPolygon
        poly = QPolygon([QPoint(*p) for p in points])
        painter.drawPolygon(poly)


class PipelineFlowView(QWidget):
    """Full horizontal pipeline visualization with all 8 stages."""

    stage_clicked = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.nodes = {}
        self.connectors = []
        self._build_ui()

    def _build_ui(self):
        outer = QVBoxLayout(self)
        outer.setContentsMargins(20, 20, 20, 10)

        layout = QHBoxLayout()
        layout.setSpacing(0)
        layout.setAlignment(Qt.AlignLeft)

        for i, stage_def in enumerate(STAGE_DEFINITIONS):
            node = StageNode(stage_def)
            node.clicked.connect(self.stage_clicked.emit)
            self.nodes[stage_def["id"]] = node
            layout.addWidget(node)

            if i < len(STAGE_DEFINITIONS) - 1:
                connector = ArrowConnector()
                self.connectors.append(connector)
                layout.addWidget(connector)

        container = QWidget()
        container.setLayout(layout)
        outer.addWidget(container)

    def set_stage_status(self, stage_id: str, status: StageStatus):
        if stage_id in self.nodes:
            self.nodes[stage_id].set_status(status)

    def activate_connector(self, index: int, active: bool = True):
        if 0 <= index < len(self.connectors):
            self.connectors[index].set_active(active)

    def reset_all(self):
        for node in self.nodes.values():
            node.set_status(StageStatus.PENDING)
        for conn in self.connectors:
            conn.set_active(False)
