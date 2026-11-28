"""Erscheinungsbild der Oberfläche: Farbpalette, Stylesheet, App-Symbol."""

from __future__ import annotations

import tempfile
from pathlib import Path

from PySide6.QtGui import QColor, QIcon, QPalette, QPixmap
from PySide6.QtWidgets import QApplication, QStyle, QWidget

from ..branding import ICO_SIZES, icon_png

ACCENT = "#2F6FB3"
ACCENT_DARK = "#1D3F6E"
ACCENT_SOFT = "#E8F0FA"
BG = "#F3F5F9"
CARD = "#FFFFFF"
BORDER = "#DCE2EA"
TEXT = "#1F2933"
MUTED = "#66788A"
OK_BG, OK_FG, OK_BORDER = "#E9F6EE", "#1B7A2F", "#BFE3CA"
ERR_BG, ERR_FG, ERR_BORDER = "#FDECEE", "#B00020", "#F5C2C9"

STYLESHEET = f"""
QMainWindow, QDialog {{ background: {BG}; }}
QToolTip {{ background: {CARD}; color: {TEXT}; border: 1px solid {BORDER}; padding: 4px; }}

/* Kopfbereich */
#Header {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {ACCENT_DARK}, stop:1 {ACCENT});
}}
#Header QLabel {{ color: white; background: transparent; }}
#HeaderTitle {{ font-size: 17pt; font-weight: 700; }}
#HeaderSub {{ color: rgba(255, 255, 255, 0.82); }}
#HeaderCaption {{ color: rgba(255, 255, 255, 0.75); font-size: 8pt; }}
#HeaderTotal {{ font-size: 16pt; font-weight: 700; }}
#Badge {{
    background: rgba(255, 255, 255, 0.18); border: 1px solid rgba(255, 255, 255, 0.35);
    border-radius: 10px; padding: 2px 10px; font-weight: 600;
}}

/* Werkzeugleiste */
QToolBar {{
    background: {CARD}; border: none; border-bottom: 1px solid {BORDER};
    padding: 4px 8px; spacing: 2px;
}}
QToolBar::separator {{ background: {BORDER}; width: 1px; margin: 4px 6px; }}
QToolButton {{ border-radius: 6px; padding: 5px 9px; color: {TEXT}; }}
QToolButton:hover {{ background: {ACCENT_SOFT}; }}
QToolButton:pressed {{ background: #D5E3F5; }}
QToolButton#PrimaryTool {{ background: {ACCENT}; color: white; font-weight: 600; }}
QToolButton#PrimaryTool:hover {{ background: {ACCENT_DARK}; }}

/* Registerkarten */
QTabWidget::pane {{ border: none; background: {BG}; }}
QTabBar {{ background: transparent; }}
QTabBar::tab {{
    background: transparent; color: {MUTED}; padding: 9px 16px; margin-right: 2px;
    border: none; border-bottom: 3px solid transparent; font-weight: 600;
}}
QTabBar::tab:selected {{ color: {ACCENT_DARK}; border-bottom: 3px solid {ACCENT}; }}
QTabBar::tab:hover:!selected {{ color: {ACCENT_DARK}; border-bottom: 3px solid {BORDER}; }}
QScrollArea, QScrollArea > QWidget > QWidget {{ background: transparent; }}

/* Karten */
QGroupBox {{
    background: {CARD}; border: 1px solid {BORDER}; border-radius: 10px;
    margin-top: 14px; padding: 12px 10px 8px 10px; font-weight: 600; color: {TEXT};
}}
QGroupBox::title {{
    subcontrol-origin: margin; subcontrol-position: top left; left: 12px; top: 2px;
    padding: 0 4px; color: {ACCENT_DARK};
}}
QGroupBox QLabel, QGroupBox QCheckBox, QGroupBox QRadioButton {{ font-weight: normal; }}

/* Eingabefelder */
QLineEdit, QPlainTextEdit, QSpinBox, QDateEdit, QComboBox {{
    background: {CARD}; border: 1px solid #C9D2DE; border-radius: 6px; padding: 3px 7px;
    color: {TEXT}; selection-background-color: {ACCENT}; font-weight: normal;
    min-height: 20px;
}}
QLineEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDateEdit:focus, QComboBox:focus {{
    border: 1px solid {ACCENT};
}}
QLineEdit:disabled, QSpinBox:disabled, QDateEdit:disabled, QComboBox:disabled {{
    background: #F0F2F5; color: #9AA5B1;
}}
QComboBox::drop-down, QDateEdit::drop-down {{
    border: none; width: 22px; subcontrol-origin: padding; subcontrol-position: center right;
}}
QSpinBox {{ padding-right: 22px; }}
QSpinBox::up-button, QSpinBox::down-button {{
    subcontrol-origin: border; width: 20px; border: none; background: transparent;
}}
QSpinBox::up-button {{ subcontrol-position: top right; margin-top: 2px; }}
QSpinBox::down-button {{ subcontrol-position: bottom right; margin-bottom: 2px; }}
QSpinBox::up-button:hover, QSpinBox::down-button:hover {{ background: {ACCENT_SOFT}; }}
QComboBox QAbstractItemView {{
    background: {CARD}; border: 1px solid {BORDER}; selection-background-color: {ACCENT_SOFT};
    selection-color: {TEXT}; outline: none;
}}

/* Schaltflächen */
QPushButton {{
    background: {CARD}; border: 1px solid #C9D2DE; border-radius: 6px; padding: 6px 14px;
    color: {TEXT}; font-weight: normal;
}}
QPushButton:hover {{ background: {ACCENT_SOFT}; border-color: {ACCENT}; }}
QPushButton:pressed {{ background: #D5E3F5; }}
QPushButton:disabled {{ color: #9AA5B1; background: #F0F2F5; border-color: {BORDER}; }}
QPushButton#Primary, QPushButton:default {{
    background: {ACCENT}; color: white; border: 1px solid {ACCENT}; font-weight: 600;
    padding: 7px 18px;
}}
QPushButton#Primary:hover, QPushButton:default:hover {{
    background: {ACCENT_DARK}; border-color: {ACCENT_DARK};
}}

/* Tabellen und Listen */
QTableWidget, QTreeWidget {{
    background: {CARD}; border: 1px solid {BORDER}; border-radius: 8px;
    gridline-color: #EDF1F6; alternate-background-color: #F7F9FC;
    selection-background-color: {ACCENT_SOFT}; selection-color: {TEXT};
}}
QHeaderView::section {{
    background: #EEF2F7; color: #334155; padding: 6px 8px; border: none;
    border-bottom: 1px solid {BORDER}; border-right: 1px solid #E5EAF1; font-weight: 600;
}}
QTableCornerButton::section {{ background: #EEF2F7; border: none; }}

/* Prüfergebnis */
QLabel#CheckSummary {{
    border-radius: 8px; padding: 10px 14px; font-weight: 700;
    background: {CARD}; color: {MUTED}; border: 1px solid {BORDER};
}}
QLabel#CheckSummary[state="ok"] {{
    background: {OK_BG}; color: {OK_FG}; border: 1px solid {OK_BORDER};
}}
QLabel#CheckSummary[state="error"] {{
    background: {ERR_BG}; color: {ERR_FG}; border: 1px solid {ERR_BORDER};
}}
QLabel#Hint {{ color: {MUTED}; }}

/* Statusleiste */
QStatusBar {{ background: {CARD}; border-top: 1px solid {BORDER}; color: {MUTED}; }}
QStatusBar QLabel#StatusTotals {{ color: {TEXT}; font-weight: 600; padding: 0 8px; }}
QMenuBar {{ background: {CARD}; }}
QMenuBar::item:selected {{ background: {ACCENT_SOFT}; border-radius: 4px; }}
QMenu {{ background: {CARD}; border: 1px solid {BORDER}; padding: 4px; }}
QMenu::item {{ padding: 5px 22px; border-radius: 4px; }}
QMenu::item:selected {{ background: {ACCENT_SOFT}; color: {TEXT}; }}
"""


def _arrow_pixmap(direction: str, color: str, width: int = 10, height: int = 6) -> QPixmap:
    """Kleiner Winkelpfeil (Chevron) für Auswahl- und Zahlenfelder."""
    from PySide6.QtCore import QPointF, Qt
    from PySide6.QtGui import QPainter, QPen

    scale = 4
    pixmap = QPixmap(width * scale, height * scale)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    pen = QPen(QColor(color), 1.7 * scale)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    w, h, m = width * scale, height * scale, 1.2 * scale
    if direction == "down":
        points = [QPointF(m, m), QPointF(w / 2, h - m), QPointF(w - m, m)]
    elif direction == "up":
        points = [QPointF(m, h - m), QPointF(w / 2, m), QPointF(w - m, h - m)]
    else:  # right
        points = [QPointF(m, m), QPointF(w - m, h / 2), QPointF(m, h - m)]
    painter.drawPolyline(points)
    painter.end()
    return pixmap


def _asset_dir() -> Path:
    from .. import __version__

    directory = Path(tempfile.gettempdir()) / f"autoferd-style-{__version__}"
    directory.mkdir(parents=True, exist_ok=True)
    return directory


def _arrow_rules() -> str:
    """Stylesheet-Regeln für Pfeile (Bilder werden einmalig als PNG abgelegt)."""
    directory = _asset_dir()
    files = {}
    for name, direction, color in (("down", "down", "#4A5A6B"), ("up", "up", "#4A5A6B"),
                                   ("down-disabled", "down", "#B4BEC9")):
        path = directory / f"{name}.png"
        if not path.exists():
            _arrow_pixmap(direction, color).save(str(path), "PNG")
        files[name] = path.as_posix()
    return f"""
QComboBox::down-arrow, QDateEdit::down-arrow {{
    image: url("{files['down']}"); width: 10px; height: 6px;
}}
QComboBox::down-arrow:disabled, QDateEdit::down-arrow:disabled {{
    image: url("{files['down-disabled']}");
}}
QSpinBox::up-arrow {{ image: url("{files['up']}"); width: 9px; height: 5px; }}
QSpinBox::down-arrow {{ image: url("{files['down']}"); width: 9px; height: 5px; }}
"""


def primary_icon() -> QIcon:
    """Weißer Pfeil für die Hauptaktion (auf Akzentfarbe)."""
    return QIcon(_arrow_pixmap("right", "#FFFFFF", 8, 12))


def palette() -> QPalette:
    pal = QPalette()
    roles = {
        QPalette.ColorRole.Window: BG, QPalette.ColorRole.WindowText: TEXT,
        QPalette.ColorRole.Base: CARD, QPalette.ColorRole.AlternateBase: "#F7F9FC",
        QPalette.ColorRole.Text: TEXT, QPalette.ColorRole.Button: CARD,
        QPalette.ColorRole.ButtonText: TEXT, QPalette.ColorRole.Highlight: ACCENT,
        QPalette.ColorRole.HighlightedText: "#FFFFFF", QPalette.ColorRole.ToolTipBase: CARD,
        QPalette.ColorRole.ToolTipText: TEXT, QPalette.ColorRole.PlaceholderText: "#94A3B8",
        QPalette.ColorRole.Link: ACCENT,
    }
    for role, color in roles.items():
        pal.setColor(role, QColor(color))
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.Text, QColor("#9AA5B1"))
    pal.setColor(QPalette.ColorGroup.Disabled, QPalette.ColorRole.ButtonText, QColor("#9AA5B1"))
    return pal


def app_icon() -> QIcon:
    icon = QIcon()
    for size in ICO_SIZES:
        pixmap = QPixmap()
        pixmap.loadFromData(icon_png(size), "PNG")
        icon.addPixmap(pixmap)
    return icon


def apply_style(app: QApplication) -> None:
    """Einheitliches, helles Erscheinungsbild unabhängig vom Betriebssystem-Theme."""
    app.setStyle("Fusion")
    app.setPalette(palette())
    font = app.font()
    if font.pointSizeF() < 9.5:
        font.setPointSizeF(9.5)
        app.setFont(font)
    app.setStyleSheet(STYLESHEET + _arrow_rules())
    app.setWindowIcon(app_icon())


def std_icon(widget: QWidget, name: str) -> QIcon:
    return widget.style().standardIcon(getattr(QStyle.StandardPixmap, name))


def set_state(widget: QWidget, state: str) -> None:
    """Dynamische Eigenschaft für das Stylesheet setzen und neu anwenden."""
    widget.setProperty("state", state)
    widget.style().unpolish(widget)
    widget.style().polish(widget)
