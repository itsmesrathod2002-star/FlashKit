"""
Look of the MTKClient window: one style sheet, two palettes.

Colours carry meaning: "accent" (teal) reads and connects, "write" (copper)
changes data on the phone, "erase" (red) destroys it. Custom painted widgets
and icons take their colours from PALETTES as well.
"""
import os

_ICONS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "icons").replace("\\", "/")

PALETTES = {
    "dark": {
        "bg": "#141819", "side": "#101415", "surface": "#1C2122", "raised": "#252C2D", "hover": "#2B3435",
        "line": "#2F393A", "strong": "#465354", "text": "#E9EFEE", "muted": "#9AA9A8", "faint": "#6F7E7D",
        "accent": "#35BDAB", "accent_hover": "#4FD0BF", "accent_soft": "#17322F", "on_accent": "#05211D",
        "write": "#E0975A", "write_hover": "#EDAB74", "write_soft": "#38291D", "on_write": "#2A1504",
        "erase": "#EC7269", "erase_hover": "#F48C84", "erase_soft": "#3A2120", "on_erase": "#2D0805",
        "log": "#0D1011", "check": "check_dark.svg",
    },
    "light": {
        "bg": "#EFF3F2", "side": "#E4EAE8", "surface": "#FFFFFF", "raised": "#F3F6F5", "hover": "#E6EDEB",
        "line": "#D3DCDA", "strong": "#A9B8B5", "text": "#14201E", "muted": "#51625F", "faint": "#73837F",
        "accent": "#0B7568", "accent_hover": "#096056", "accent_soft": "#D8EEEA", "on_accent": "#FFFFFF",
        "write": "#A2521A", "write_hover": "#874213", "write_soft": "#F8E7DA", "on_write": "#FFFFFF",
        "erase": "#B73830", "erase_hover": "#982B24", "erase_soft": "#F9E1DF", "on_erase": "#FFFFFF",
        "log": "#FAFCFB", "check": "check_white.svg",
    },
}


def palette(is_dark: bool) -> dict:
    return PALETTES["dark" if is_dark else "light"]


_STYLE = """
* { font-family: "Segoe UI", "Inter", "Noto Sans", sans-serif; font-size: 10pt; }
QMainWindow, QDialog, QMessageBox { background-color: @bg; }
QWidget { color: @text; }
QLabel, QCheckBox { background: transparent; }
QToolTip { background-color: @raised; color: @text; border: 1px solid @strong; padding: 5px 8px; }

/* Menus */
QMenuBar { background-color: @side; border-bottom: 1px solid @line; padding: 2px 8px; }
QMenuBar::item { background: transparent; color: @muted; padding: 5px 10px; border-radius: 6px; }
QMenuBar::item:selected { background-color: @hover; color: @text; }
QMenu { background-color: @surface; border: 1px solid @strong; padding: 5px; }
QMenu::item { padding: 7px 28px 7px 26px; border-radius: 6px; }
QMenu::item:selected { background-color: @hover; }
QMenu::item:disabled { color: @faint; }
QMenu::separator { height: 1px; background-color: @line; margin: 5px 8px; }

/* Window areas */
QWidget#sidebar { background-color: @side; border-right: 1px solid @line; }
QWidget#contentArea, QWidget#pageContainer, QStackedWidget, QWidget#rowContainer,
QScrollArea, QWidget#pageScrollViewport { background: transparent; border: none; }

/* Type */
QLabel#appTitle, QLabel[qcRole="pageTitle"], QLabel[qcRole="cardTitle"], QLabel[qcRole="heroHeadline"],
QLabel[qcRole="stepNumber"], QLabel[qcRole="rowTitle"] { font-family: "Bahnschrift", "Segoe UI Semibold", "Segoe UI", sans-serif; }
QLabel#appTitle { font-size: 14pt; }
QLabel[qcRole="pageTitle"] { font-size: 19pt; }
QLabel[qcRole="heroHeadline"] { font-size: 20pt; }
QLabel[qcRole="cardTitle"] { font-size: 12.5pt; }
QLabel[qcRole="rowTitle"] { font-size: 11pt; }
QLabel[qcRole="stepNumber"] { font-size: 22pt; color: @accent; }
QLabel[qcRole="subtitle"], QLabel[qcRole="heroSubtitle"], QLabel[qcRole="metricLabel"],
QLabel#appVersion, QLabel#statusDetail, QLabel#logCountLabel, QLabel#logLastLine { color: @muted; }
QLabel[qcRole="metricLabel"], QLabel[qcRole="columnTitle"], QLabel#appVersion, QLabel#statusDetail,
QLabel#logCountLabel, QLabel[qcRole="hint"] { font-size: 9pt; }
QLabel[qcRole="columnTitle"], QLabel[qcRole="hint"] { color: @faint; }
QLabel[qcRole="metricValue"], QLabel#partSizeLabel, QLabel#logLastLine {
    font-family: "Cascadia Mono", "Consolas", "DejaVu Sans Mono", monospace; font-size: 9.5pt; }
QLabel[qcRole="metricValue"] { min-height: 20px; }
QLabel#partSizeLabel { color: @muted; }
QLabel[qcRole="summary"] { font-weight: 600; }
QLabel[qcRole="noMatch"] { color: @muted; padding: 28px; }

/* Panels */
QFrame[qcRole="card"], QFrame#heroCard, QFrame[qcRole="tableCard"], QFrame#progressCard {
    background-color: @surface; border: 1px solid @line; border-radius: 12px; }
QFrame[qcRole="divider"] { background-color: @line; border: none; min-height: 1px; max-height: 1px; }

/* Device status in the sidebar */
QPushButton#statusPill { background-color: @surface; border: 1px solid @line; border-radius: 10px; padding: 0;
    min-height: 54px; }
QPushButton#statusPill:hover { border-color: @strong; }
QPushButton#statusPill[state="connected"] { background-color: @accent_soft; border-color: @accent; }
QPushButton#statusPill[state="connecting"] { background-color: @write_soft; border-color: @write; }
QPushButton#statusPill[state="error"] { background-color: @erase_soft; border-color: @erase; }
QLabel#statusDot { min-width: 10px; max-width: 10px; min-height: 10px; max-height: 10px; border-radius: 5px;
    background-color: @faint; }
QLabel#statusDot[state="connected"] { background-color: @accent; }
QLabel#statusDot[state="connecting"] { background-color: @write; }
QLabel#statusDot[state="error"] { background-color: @erase; }
QLabel#statusText { font-weight: 600; }

/* Buttons */
QPushButton { background-color: @raised; color: @text; border: 1px solid @line; border-radius: 8px;
    padding: 6px 14px; min-height: 20px; }
QPushButton:hover { background-color: @hover; border-color: @strong; }
QPushButton:pressed { background-color: @line; }
QPushButton:focus { border: 1px solid @accent; }
QPushButton:disabled { color: @faint; background-color: transparent; border-color: @line; }

QPushButton[qcRole="navBtn"] { background: transparent; border: 1px solid transparent; text-align: left;
    padding: 8px 12px; font-size: 10.5pt; }
QPushButton[qcRole="navBtn"]:hover { background-color: @hover; }
QPushButton[qcRole="navBtn"]:focus { border-color: @strong; }
QPushButton[qcRole="navBtn"]:checked { background-color: @accent_soft; color: @accent; font-weight: 600; }
QPushButton[qcRole="navBtn"]:disabled { color: @faint; }

QPushButton[qcRole="quietBtn"] { background: transparent; border-color: transparent; color: @muted; padding: 5px 10px; }
QPushButton[qcRole="quietBtn"]:hover { background-color: @hover; color: @text; }
QPushButton[qcRole="quietBtn"]:focus { border-color: @accent; }
QPushButton[qcRole="sideBtn"] { background: transparent; border: 1px solid transparent; text-align: left;
    padding: 8px 12px; color: @muted; }
QPushButton[qcRole="sideBtn"]:hover { background-color: @hover; color: @text; }
QPushButton[qcRole="sideBtn"]:focus { border-color: @strong; }
QPushButton[qcRole="iconBtn"] { background: transparent; border-color: transparent; padding: 4px;
    min-width: 20px; max-width: 20px; }
QPushButton[qcRole="iconBtn"]:hover { background-color: @hover; }
QPushButton[qcRole="iconBtn"]:focus { border-color: @accent; }

QPushButton[qcRole="primaryBtn"], QPushButton[qcRole="writeBtn"], QPushButton[qcRole="eraseBtn"] {
    font-weight: 600; padding: 8px 20px; border: 1px solid transparent; }
QPushButton[qcRole="primaryBtn"] { background-color: @accent; color: @on_accent; }
QPushButton[qcRole="primaryBtn"]:hover { background-color: @accent_hover; }
QPushButton[qcRole="writeBtn"] { background-color: @write; color: @on_write; }
QPushButton[qcRole="writeBtn"]:hover { background-color: @write_hover; }
QPushButton[qcRole="eraseBtn"] { background-color: @erase; color: @on_erase; }
QPushButton[qcRole="eraseBtn"]:hover { background-color: @erase_hover; }
QPushButton[qcRole="primaryBtn"]:focus, QPushButton[qcRole="writeBtn"]:focus,
QPushButton[qcRole="eraseBtn"]:focus { border-color: @text; }
QPushButton[qcRole="primaryBtn"]:disabled, QPushButton[qcRole="writeBtn"]:disabled,
QPushButton[qcRole="eraseBtn"]:disabled { background-color: @raised; color: @faint; }

QPushButton[qcRole="readAction"] { color: @accent; }
QPushButton[qcRole="writeAction"] { color: @write; }
QPushButton[qcRole="eraseAction"] { color: @erase; }
QPushButton[qcRole="readAction"]:hover { background-color: @accent_soft; border-color: @accent; }
QPushButton[qcRole="writeAction"]:hover { background-color: @write_soft; border-color: @write; }
QPushButton[qcRole="eraseAction"]:hover { background-color: @erase_soft; border-color: @erase; }
QPushButton[qcRole="readAction"]:disabled, QPushButton[qcRole="writeAction"]:disabled,
QPushButton[qcRole="eraseAction"]:disabled { color: @faint; }

/* Inputs */
QLineEdit { background-color: @surface; border: 1px solid @line; border-radius: 8px; padding: 6px 10px;
    selection-background-color: @accent; selection-color: @on_accent; }
QLineEdit:hover { border-color: @strong; }
QLineEdit:focus { border-color: @accent; }
QLineEdit#fileField, QLineEdit#fileField:disabled { background: transparent; border-color: transparent; color: @muted; padding: 4px; }
QLineEdit#fileField:enabled { color: @text; }
QCheckBox { spacing: 9px; }
QCheckBox::indicator { width: 16px; height: 16px; border-radius: 5px; border: 1px solid @strong; background-color: @bg; }
QCheckBox::indicator:hover, QCheckBox:focus::indicator { border-color: @accent; }
QCheckBox::indicator:checked { background-color: @accent; border-color: @accent; image: url("@icons/@check"); }
QCheckBox:disabled { color: @faint; }
QWidget#partRow[mode="write"] QCheckBox::indicator:checked { background-color: @write; border-color: @write; }
QWidget#partRow[mode="erase"] QCheckBox::indicator:checked { background-color: @erase; border-color: @erase; }

/* Partition list */
QWidget#partRow { background: transparent; border-bottom: 1px solid @line; }
QWidget#partRow:hover { background-color: @raised; }
QWidget#partRow[selected="true"] { background-color: @accent_soft; }
QWidget#partRow[mode="write"][selected="true"] { background-color: @write_soft; }
QWidget#partRow[dangerSelected="true"] { background-color: @erase_soft; }

/* Progress */
QProgressBar { background-color: @raised; border: none; border-radius: 3px; min-height: 6px; max-height: 6px; }
QProgressBar::chunk { background-color: @accent; border-radius: 3px; }

/* Log drawer */
QWidget#logPanel { background-color: @log; border-top: 1px solid @line; }
QWidget#logHeader { background-color: @side; border-top: 1px solid @line; }
QPlainTextEdit#logBox { background-color: @log; color: @text; border: none; padding: 8px 14px;
    font-family: "Cascadia Mono", "Consolas", "DejaVu Sans Mono", monospace; font-size: 9.5pt;
    selection-background-color: @accent; selection-color: @on_accent; }

/* Tables and lists */
QTableWidget, QListWidget { background-color: @surface; alternate-background-color: @raised; border: 1px solid @line;
    border-radius: 10px; gridline-color: @line; outline: none;
    selection-background-color: @accent_soft; selection-color: @text; }
QTableWidget#keytable { border: none; border-radius: 0; }
QListWidget::item { padding: 8px 10px; }
QListWidget::item:selected { background-color: @accent_soft; color: @accent; }
QHeaderView, QHeaderView::section, QTableCornerButton::section { background-color: @surface; }
QHeaderView::section { color: @faint; border: none; border-bottom: 1px solid @line; padding: 8px 10px; font-size: 9pt; }

QSplitter::handle { background: transparent; }
QSplitter::handle:hover { background-color: @accent; }
QScrollBar { background: transparent; border: none; margin: 2px; }
QScrollBar:vertical { width: 10px; }
QScrollBar:horizontal { height: 10px; }
QScrollBar::handle { background-color: @line; border-radius: 3px; min-height: 30px; min-width: 30px; }
QScrollBar::handle:hover { background-color: @strong; }
QScrollBar::add-line, QScrollBar::sub-line { width: 0; height: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
"""


def _build(colors: dict) -> str:
    style = _STYLE.replace("@icons", _ICONS)
    # Longest names first, "@accent" is a prefix of "@accent_soft"
    for name in sorted(colors, key=len, reverse=True):
        style = style.replace("@" + name, colors[name])
    return style


LIGHT_THEME = _build(PALETTES["light"])
DARK_THEME = _build(PALETTES["dark"])
