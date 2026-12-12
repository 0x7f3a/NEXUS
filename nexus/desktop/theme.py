"""NEXUS design tokens and the single application stylesheet.

Palette: obsidian black, charcoal, graphite, warm off-white and refined gold.
Every widget style in NEXUS derives from these tokens.
"""

from __future__ import annotations

from dataclasses import dataclass

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication


@dataclass(frozen=True)
class Palette:
    bg: str = "#0B0B0C"
    bg_secondary: str = "#141416"
    panel: str = "#1B1B1F"
    panel_alt: str = "#16161A"
    border: str = "#303034"
    border_strong: str = "#3D3D42"
    text: str = "#E8E6E0"
    text_muted: str = "#A09F9A"
    text_dim: str = "#66666A"
    gold: str = "#C5A253"
    gold_muted: str = "#A88A46"
    gold_pale: str = "#E1C77D"
    danger: str = "#B4534B"
    ok: str = "#7C8F6A"


COLORS = Palette()

SPACE = {"xs": 4, "sm": 8, "md": 12, "lg": 16, "xl": 24, "2xl": 32, "3xl": 48}
RADIUS = {"sm": 3, "md": 6, "lg": 10}
SIZES = {"topbar": 64, "rail": 72, "rail_open": 236, "inspector": 348}

SANS_CANDIDATES = ("Inter", "Noto Sans", "IBM Plex Sans", "Cantarell", "DejaVu Sans", "FreeSans")
MONO_CANDIDATES = ("JetBrains Mono", "IBM Plex Mono", "DejaVu Sans Mono", "Liberation Mono", "monospace")


@dataclass(frozen=True)
class Typography:
    sans: str
    mono: str


def resolve_typography() -> Typography:
    available = set(QFontDatabase.families())
    sans = next((name for name in SANS_CANDIDATES if name in available), "Sans Serif")
    mono = next((name for name in MONO_CANDIDATES if name in available), "Monospace")
    return Typography(sans=sans, mono=mono)


def apply_theme(app: QApplication) -> Typography:
    typography = resolve_typography()
    font = QFont(typography.sans)
    font.setPointSizeF(10.0)
    font.setHintingPreference(QFont.PreferFullHinting)
    app.setFont(font)
    app.setStyleSheet(build_stylesheet(typography))
    return typography


def build_stylesheet(typography: Typography) -> str:
    c = COLORS
    sans = typography.sans
    mono = typography.mono
    return f"""
* {{
    font-family: "{sans}";
    outline: 0;
}}
QWidget {{
    color: {c.text};
    selection-background-color: {c.gold_muted};
    selection-color: {c.bg};
}}
QMainWindow, QDialog, QStackedWidget, QMessageBox {{
    background: {c.bg};
}}
QToolTip {{
    background: {c.panel};
    color: {c.text};
    border: 1px solid {c.border};
    padding: 6px 8px;
    font-size: 11px;
}}
QLabel {{
    background: transparent;
    color: {c.text};
}}
QLabel[role="muted"] {{ color: {c.text_muted}; }}
QLabel[role="dim"] {{ color: {c.text_dim}; }}
QLabel[role="gold"] {{ color: {c.gold}; }}
QLabel[role="mono"] {{ font-family: "{mono}"; color: {c.text_muted}; font-size: 11px; }}
QLabel[role="title"] {{ font-size: 22px; font-weight: 600; letter-spacing: 0.2px; }}
QLabel[role="heading"] {{ font-size: 16px; font-weight: 600; }}
QLabel[role="subheading"] {{ font-size: 13px; font-weight: 600; color: {c.text}; }}
QLabel[role="caption"] {{ font-size: 11px; color: {c.text_muted}; }}
QLabel[role="eyebrow"] {{
    font-size: 10px;
    font-weight: 600;
    color: {c.gold};
    letter-spacing: 2.2px;
}}
QLabel[role="wordmark"] {{
    font-size: 17px;
    font-weight: 600;
    letter-spacing: 5px;
    color: {c.text};
}}
QLabel[role="metric"] {{
    font-size: 26px;
    font-weight: 600;
    color: {c.text};
}}
QLabel[role="chip"] {{
    background: {c.bg_secondary};
    border: 1px solid {c.border};
    border-radius: 10px;
    color: {c.text_muted};
    font-size: 9.5px;
    padding: 0px 9px;
    min-height: 19px;
    max-height: 19px;
}}
QLabel[role="divider"] {{ background: {c.border}; max-height: 1px; min-height: 1px; }}

/* Surfaces */
QFrame#TopBar {{
    background: {c.bg_secondary};
    border-bottom: 1px solid {c.border};
}}
QFrame#Rail {{
    background: {c.bg_secondary};
    border-right: 1px solid {c.border};
}}
QFrame[surface="card"] {{
    background: {c.panel_alt};
    border: 1px solid {c.border};
    border-radius: {RADIUS['md']}px;
}}
QFrame[surface="panel"] {{
    background: {c.bg_secondary};
    border-left: 1px solid {c.border};
}}
QFrame[surface="toolbar"] {{
    background: {c.bg_secondary};
    border-bottom: 1px solid {c.border};
}}
QFrame[surface="status"] {{
    background: {c.bg_secondary};
    border-top: 1px solid {c.border};
}}
QScrollArea {{ border: none; background: transparent; }}
QScrollArea > QWidget > QWidget {{ background: transparent; }}

/* Buttons */
QPushButton {{
    background: {c.panel};
    color: {c.text};
    border: 1px solid {c.border};
    border-radius: {RADIUS['sm']}px;
    padding: 7px 14px;
    font-size: 12px;
    font-weight: 500;
}}
QPushButton:hover {{
    background: #222227;
    border-color: {c.border_strong};
}}
QPushButton:pressed {{ background: #101013; }}
QPushButton:focus {{
    border: 1px solid {c.gold_muted};
}}
QPushButton:disabled {{
    color: {c.text_dim};
    background: {c.bg_secondary};
    border-color: #242428;
}}
QPushButton[variant="primary"] {{
    background: {c.gold};
    color: #14120C;
    border: 1px solid {c.gold};
    font-weight: 600;
}}
QPushButton[variant="primary"]:hover {{ background: {c.gold_pale}; border-color: {c.gold_pale}; }}
QPushButton[variant="primary"]:pressed {{ background: {c.gold_muted}; }}
QPushButton[variant="primary"]:disabled {{
    background: #3A3323;
    border-color: #3A3323;
    color: #8C8168;
}}
QPushButton[variant="ghost"] {{
    background: transparent;
    border: 1px solid transparent;
    color: {c.text_muted};
}}
QPushButton[variant="ghost"]:hover {{
    color: {c.text};
    border-color: {c.border};
    background: {c.panel};
}}
QPushButton[variant="danger"] {{
    background: transparent;
    border: 1px solid {c.border};
    color: #C7736A;
}}
QPushButton[variant="danger"]:hover {{
    border-color: {c.danger};
    background: rgba(180, 83, 75, 0.10);
}}
QPushButton[variant="link"] {{
    background: transparent;
    border: none;
    color: {c.gold};
    padding: 2px 0;
    text-align: left;
}}
QPushButton[variant="link"]:hover {{ color: {c.gold_pale}; }}
QPushButton[variant="tool"] {{
    background: transparent;
    border: 1px solid transparent;
    padding: 5px 9px;
    color: {c.text_muted};
    font-size: 11px;
}}
QPushButton[variant="tool"]:hover {{
    background: {c.panel};
    border-color: {c.border};
    color: {c.text};
}}
QPushButton[variant="tool"]:checked {{
    background: rgba(197, 162, 83, 0.14);
    border-color: {c.gold_muted};
    color: {c.gold_pale};
}}
QPushButton[variant="nav"] {{
    background: transparent;
    border: none;
    border-left: 2px solid transparent;
    color: {c.text_muted};
    text-align: left;
    padding: 9px 12px;
    font-size: 12px;
}}
QPushButton[variant="nav"]:hover {{ color: {c.text}; background: #17171A; }}
QPushButton[variant="nav"]:checked {{
    color: {c.text};
    background: #19181A;
    border-left: 2px solid {c.gold};
}}
QPushButton[variant="card"] {{
    background: {c.panel_alt};
    border: 1px solid {c.border};
    border-radius: {RADIUS['md']}px;
    text-align: left;
    padding: 14px 16px;
}}
QPushButton[variant="card"]:hover {{
    border-color: {c.gold_muted};
    background: #19191D;
}}

/* Inputs */
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background: {c.panel_alt};
    border: 1px solid {c.border};
    border-radius: {RADIUS['sm']}px;
    padding: 6px 9px;
    color: {c.text};
    font-size: 12px;
    selection-background-color: {c.gold_muted};
    selection-color: {c.bg};
}}
QLineEdit:hover, QTextEdit:hover, QComboBox:hover, QSpinBox:hover {{ border-color: {c.border_strong}; }}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus,
QDoubleSpinBox:focus, QComboBox:focus {{ border-color: {c.gold}; }}
QLineEdit:disabled, QTextEdit:disabled, QComboBox:disabled, QSpinBox:disabled {{
    color: {c.text_dim};
    background: #121214;
}}
QLineEdit[role="search"] {{ padding-left: 10px; }}
QComboBox::drop-down {{ border: none; width: 18px; }}
QComboBox QAbstractItemView {{
    background: {c.panel};
    border: 1px solid {c.border};
    color: {c.text};
    selection-background-color: #2A2820;
    selection-color: {c.gold_pale};
    padding: 4px;
}}
QSpinBox::up-button, QSpinBox::down-button,
QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
    width: 14px; border: none; background: {c.panel};
}}
QCheckBox {{ spacing: 8px; color: {c.text}; font-size: 12px; background: transparent; }}
QCheckBox::indicator {{
    width: 14px; height: 14px;
    border: 1px solid {c.border_strong};
    border-radius: 2px;
    background: {c.panel_alt};
}}
QCheckBox::indicator:checked {{
    background: {c.gold};
    border-color: {c.gold};
}}
QCheckBox::indicator:hover {{ border-color: {c.gold_muted}; }}

/* Lists and tables */
QListWidget, QTreeWidget, QTableWidget {{
    background: {c.panel_alt};
    border: 1px solid {c.border};
    border-radius: {RADIUS['md']}px;
    color: {c.text};
    font-size: 12px;
    alternate-background-color: {c.bg_secondary};
}}
QListWidget::item {{
    padding: 9px 10px;
    border-bottom: 1px solid #242428;
}}
QListWidget::item:hover {{ background: #1E1E22; }}
QListWidget::item:selected {{
    background: #22201A;
    color: {c.gold_pale};
    border-left: 2px solid {c.gold};
}}
QTableWidget::item {{ padding: 7px 8px; border-bottom: 1px solid #242428; }}
QTableWidget::item:selected {{ background: #22201A; color: {c.gold_pale}; }}
QHeaderView::section {{
    background: {c.bg_secondary};
    color: {c.text_muted};
    border: none;
    border-bottom: 1px solid {c.border};
    padding: 7px 8px;
    font-size: 10px;
    font-weight: 600;
    letter-spacing: 1.2px;
    text-transform: uppercase;
}}
QTableCornerButton::section {{ background: {c.bg_secondary}; border: none; }}

/* Scroll bars */
QScrollBar:vertical {{ background: transparent; width: 10px; margin: 2px; }}
QScrollBar::handle:vertical {{ background: #2E2E33; border-radius: 4px; min-height: 24px; }}
QScrollBar::handle:vertical:hover {{ background: #3C3C42; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; margin: 2px; }}
QScrollBar::handle:horizontal {{ background: #2E2E33; border-radius: 4px; min-width: 24px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {{ background: transparent; }}

/* Progress */
QProgressBar {{
    background: {c.bg};
    border: 1px solid {c.border};
    border-radius: 2px;
    height: 5px;
    text-align: center;
}}
QProgressBar::chunk {{ background: {c.gold}; border-radius: 2px; }}

/* Splitter / menus */
QSplitter::handle {{ background: {c.border}; width: 1px; }}
QMenu {{
    background: {c.panel};
    border: 1px solid {c.border};
    padding: 4px;
}}
QMenu::item {{ padding: 6px 20px 6px 12px; color: {c.text}; }}
QMenu::item:selected {{ background: #22201A; color: {c.gold_pale}; }}
QMenu::separator {{ height: 1px; background: {c.border}; margin: 4px 6px; }}
QDialogButtonBox QPushButton {{ min-width: 84px; }}
QMessageBox {{ background: {c.bg_secondary}; }}
QGraphicsView {{ background: {c.bg}; border: none; }}
"""
