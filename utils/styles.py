"""
Centralized style definitions — dark neon theme matching the
'Introduction to CI/CD' DevOps Journey visual identity.
"""

COLORS = {
    "bg_dark": "#0d0f1a",
    "bg_panel": "#131629",
    "bg_card": "#1a1f35",
    "bg_card_hover": "#212847",
    "border": "#2a3158",
    "border_light": "#3a4278",
    "text_primary": "#e0e6ff",
    "text_secondary": "#8b93b8",
    "text_dim": "#5a6188",
    "cyan": "#00f5ff",
    "purple": "#7c3aed",
    "blue": "#3b82f6",
    "green": "#10b981",
    "orange": "#f97316",
    "amber": "#f59e0b",
    "pink": "#ec4899",
    "red": "#ef4444",
    "gradient_start": "#00d4ff",
    "gradient_end": "#7c3aed",
}


MAIN_STYLESHEET = f"""
QMainWindow, QDialog {{
    background-color: {COLORS['bg_dark']};
}}

QWidget {{
    color: {COLORS['text_primary']};
    font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
}}

QLabel {{
    background: transparent;
}}

QScrollArea {{
    background: transparent;
    border: none;
}}

QScrollBar:vertical {{
    background: {COLORS['bg_panel']};
    width: 10px;
    border-radius: 5px;
}}
QScrollBar::handle:vertical {{
    background: {COLORS['border_light']};
    border-radius: 5px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: {COLORS['cyan']};
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

QScrollBar:horizontal {{
    background: {COLORS['bg_panel']};
    height: 10px;
    border-radius: 5px;
}}
QScrollBar::handle:horizontal {{
    background: {COLORS['border_light']};
    border-radius: 5px;
    min-width: 30px;
}}
QScrollBar::handle:horizontal:hover {{
    background: {COLORS['cyan']};
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}

QPushButton {{
    background-color: {COLORS['bg_card']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border_light']};
    border-radius: 8px;
    padding: 9px 18px;
    font-size: 13px;
    font-weight: 600;
}}
QPushButton:hover {{
    background-color: {COLORS['bg_card_hover']};
    border: 1px solid {COLORS['cyan']};
}}
QPushButton:pressed {{
    background-color: {COLORS['border']};
}}
QPushButton:disabled {{
    color: {COLORS['text_dim']};
    border: 1px solid {COLORS['border']};
}}

QPushButton#primaryBtn {{
    background-color: {COLORS['cyan']};
    color: #0a0a14;
    border: none;
}}
QPushButton#primaryBtn:hover {{
    background-color: #33f8ff;
}}

QPushButton#successBtn {{
    background-color: {COLORS['green']};
    color: #06231a;
    border: none;
}}
QPushButton#successBtn:hover {{
    background-color: #1ce8a8;
}}

QPushButton#dangerBtn {{
    background-color: transparent;
    color: {COLORS['red']};
    border: 1px solid {COLORS['red']};
}}
QPushButton#dangerBtn:hover {{
    background-color: rgba(239, 68, 68, 0.15);
}}

QPushButton#purpleBtn {{
    background-color: {COLORS['purple']};
    color: white;
    border: none;
}}
QPushButton#purpleBtn:hover {{
    background-color: #9356f0;
}}

QLineEdit, QComboBox, QSpinBox, QTextEdit, QPlainTextEdit {{
    background-color: {COLORS['bg_panel']};
    border: 1px solid {COLORS['border']};
    border-radius: 6px;
    padding: 8px 10px;
    color: {COLORS['text_primary']};
    font-size: 13px;
    selection-background-color: {COLORS['cyan']};
    selection-color: #0a0a14;
}}
QLineEdit:focus, QComboBox:focus {{
    border: 1px solid {COLORS['cyan']};
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QComboBox QAbstractItemView {{
    background-color: {COLORS['bg_card']};
    border: 1px solid {COLORS['border_light']};
    selection-background-color: {COLORS['cyan']};
    selection-color: #0a0a14;
    padding: 4px;
}}

QGroupBox {{
    border: 1px solid {COLORS['border']};
    border-radius: 10px;
    margin-top: 12px;
    padding-top: 14px;
    font-weight: 600;
    color: {COLORS['text_secondary']};
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: {COLORS['cyan']};
}}

QRadioButton, QCheckBox {{
    spacing: 8px;
    font-size: 13px;
    color: {COLORS['text_primary']};
}}
QRadioButton::indicator, QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 2px solid {COLORS['border_light']};
    background: {COLORS['bg_panel']};
}}
QRadioButton::indicator {{
    border-radius: 9px;
}}
QRadioButton::indicator:checked, QCheckBox::indicator:checked {{
    background: {COLORS['cyan']};
    border: 2px solid {COLORS['cyan']};
}}

QProgressBar {{
    background-color: {COLORS['bg_panel']};
    border: 1px solid {COLORS['border']};
    border-radius: 6px;
    text-align: center;
    color: {COLORS['text_primary']};
    font-size: 11px;
    font-weight: 600;
    height: 16px;
}}
QProgressBar::chunk {{
    background-color: qlineargradient(x1:0, y1:0, x2:1, y2:0,
        stop:0 {COLORS['cyan']}, stop:1 {COLORS['purple']});
    border-radius: 5px;
}}

QTabWidget::pane {{
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    background: {COLORS['bg_panel']};
}}
QTabBar::tab {{
    background: {COLORS['bg_card']};
    color: {COLORS['text_secondary']};
    padding: 8px 16px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    margin-right: 2px;
}}
QTabBar::tab:selected {{
    background: {COLORS['cyan']};
    color: #0a0a14;
    font-weight: 600;
}}

QToolTip {{
    background-color: {COLORS['bg_card']};
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['cyan']};
    padding: 6px;
    border-radius: 4px;
}}

QSplitter::handle {{
    background: {COLORS['border']};
}}

QListWidget {{
    background-color: {COLORS['bg_panel']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    padding: 4px;
}}
QListWidget::item {{
    padding: 8px;
    border-radius: 6px;
}}
QListWidget::item:selected {{
    background-color: {COLORS['cyan']};
    color: #0a0a14;
}}
"""


LOG_CONSOLE_STYLE = f"""
QTextEdit {{
    background-color: #0a0c16;
    color: {COLORS['text_primary']};
    border: 1px solid {COLORS['border']};
    border-radius: 8px;
    font-family: 'Cascadia Code', 'Consolas', 'Courier New', monospace;
    font-size: 12px;
    padding: 10px;
}}
"""
