"""The three Vaykeys styles. One QSS template, three palettes."""
from string import Template

THEMES = {
    "aurora": dict(
        title="Aurora", tagline="Donker, zacht en kleurrijk — violet naar cyaan.",
        bg="#0B0F1A", sidebar="#0D1220", surface="#131A2C", input="#0F1524", border="#232C45",
        text="#E8ECF8", muted="#8A94AE", hover="#1A2238", selected="#1E2746",
        accent="#8B7CFF", accent2="#22D3EE",
        primary="qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #7C5CFF, stop:1 #22B8E6)",
        primaryHover="qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #8F74FF, stop:1 #3ACCF2)",
        onAccent="#FFFFFF", quiet="#161E33", danger="#FF6B81",
        navActive="qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 rgba(124,92,255,0.30), stop:1 rgba(34,211,238,0.10))",
        navActiveText="#FFFFFF", pillBg="rgba(34,211,238,0.14)", pillText="#67E8F9",
        radius="10px", radiusLg="16px", font="Segoe UI", head="Segoe UI", mono="Consolas",
    ),
    "daylight": dict(
        title="Daylight", tagline="Licht, rustig en zakelijk — ideaal voor kantoor.",
        bg="#F4F6F9", sidebar="#FFFFFF", surface="#FFFFFF", input="#F8FAFC", border="#E3E7EE",
        text="#0F172A", muted="#64748B", hover="#F1F5F9", selected="#EEF4FF",
        accent="#2563EB", accent2="#60A5FA",
        primary="#2563EB", primaryHover="#1D4ED8",
        onAccent="#FFFFFF", quiet="#FFFFFF", danger="#E11D48",
        navActive="#EEF4FF", navActiveText="#1D4ED8", pillBg="#DCFCE7", pillText="#15803D",
        radius="8px", radiusLg="14px", font="Segoe UI", head="Segoe UI", mono="Consolas",
    ),
    "carbon": dict(
        title="Carbon", tagline="Pikzwart met limoengroen — strak en technisch.",
        bg="#000000", sidebar="#060606", surface="#0D0D0D", input="#000000", border="#262626",
        text="#EDEDED", muted="#7C7C7C", hover="#171717", selected="#141B04",
        accent="#C6F432", accent2="#C6F432",
        primary="#C6F432", primaryHover="#D8FF5C",
        onAccent="#0A0A0A", quiet="#0D0D0D", danger="#FF5555",
        navActive="#C6F432", navActiveText="#000000", pillBg="rgba(198,244,50,0.12)", pillText="#C6F432",
        radius="4px", radiusLg="6px", font="Segoe UI", head="Consolas", mono="Consolas",
    ),
}
DEFAULT_THEME = "aurora"

QSS = Template("""
* { font-family: "$font"; font-size: 13px; }
QMainWindow, QDialog, QWidget#page, QStackedWidget, QScrollArea, QWidget#scrollBody { background: $bg; }
QWidget { color: $text; }
QFrame#sidebar { background: $sidebar; border-right: 1px solid $border; }
QLabel#brand { font-family: "$head"; font-size: 19px; font-weight: 800; color: $text; }
QLabel#brandSub, QLabel#muted { color: $muted; }
QLabel#h1 { font-family: "$head"; font-size: 24px; font-weight: 800; }
QLabel#h2 { font-family: "$head"; font-size: 15px; font-weight: 700; }
QLabel#caption { color: $muted; font-size: 11px; font-weight: 700; letter-spacing: 1px; }
QLabel#help { color: $muted; font-size: 12px; }
QLabel#pill { background: $pillBg; color: $pillText; border-radius: 10px; padding: 4px 10px; font-weight: 700; font-size: 11px; }
QLabel#pillOff { background: $hover; color: $muted; border-radius: 10px; padding: 4px 10px; font-weight: 700; font-size: 11px; }
QLabel#kbd { background: $input; border: 1px solid $border; border-bottom: 2px solid $border; border-radius: 6px; padding: 2px 8px; font-family: "$mono"; }
QLabel#empty { color: $muted; font-size: 13px; padding: 30px; }
QPushButton#nav { background: transparent; color: $muted; border: 0; border-radius: $radius; padding: 11px 14px; text-align: left; font-weight: 600; font-size: 13px; }
QPushButton#nav:hover { background: $hover; color: $text; }
QPushButton#nav:checked { background: $navActive; color: $navActiveText; }
QFrame#card { background: $surface; border: 1px solid $border; border-radius: $radiusLg; }
QFrame#tip { background: $selected; border: 1px solid $border; border-radius: $radius; }
QFrame#themeCard { background: $surface; border: 1px solid $border; border-radius: $radiusLg; }
QFrame#themeCard[active="true"] { border: 2px solid $accent; }
QLineEdit, QTextEdit, QPlainTextEdit, QComboBox, QKeySequenceEdit, QSpinBox {
    background: $input; border: 1px solid $border; border-radius: $radius; padding: 8px 10px; color: $text;
    selection-background-color: $accent; selection-color: $onAccent; }
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QComboBox:focus, QKeySequenceEdit:focus { border: 1px solid $accent; }
QComboBox::drop-down { border: 0; width: 26px; }
QComboBox QAbstractItemView { background: $surface; border: 1px solid $border; selection-background-color: $hover; selection-color: $text; color: $text; outline: 0; padding: 4px; }
QPushButton { background: $primary; color: $onAccent; border: 0; border-radius: $radius; padding: 9px 18px; font-weight: 700; }
QPushButton:hover { background: $primaryHover; }
QPushButton:disabled { background: $hover; color: $muted; }
QPushButton[quiet="true"] { background: $quiet; color: $text; border: 1px solid $border; }
QPushButton[quiet="true"]:hover { background: $hover; }
QPushButton[quiet="true"]:disabled, QPushButton[danger="true"]:disabled { color: $muted; background: transparent; }
QPushButton[danger="true"] { background: transparent; color: $danger; border: 1px solid $border; }
QPushButton[danger="true"]:hover { border-color: $danger; }
QPushButton#record { background: $danger; color: #FFFFFF; border-radius: 12px; font-size: 15px; padding: 16px 28px; }
QListWidget, QTableWidget { background: $surface; border: 1px solid $border; border-radius: $radiusLg; padding: 6px; outline: 0; }
QListWidget::item { padding: 10px 12px; border-radius: $radius; margin: 1px 0; }
QListWidget::item:hover { background: $hover; }
QListWidget::item:selected { background: $selected; color: $text; }
QTableWidget { gridline-color: transparent; }
QTableWidget::item { padding: 6px; border-bottom: 1px solid $border; }
QTableWidget::item:selected { background: $selected; color: $text; }
QHeaderView::section { background: $surface; color: $muted; border: 0; border-bottom: 1px solid $border; padding: 8px; font-weight: 700; font-size: 11px; }
QTableCornerButton::section { background: $surface; border: 0; }
QCheckBox { spacing: 8px; }
QCheckBox::indicator { width: 18px; height: 18px; border-radius: 5px; border: 1px solid $border; background: $input; }
QCheckBox::indicator:checked { background: $accent; border-color: $accent; }
QTextEdit#log { font-family: "$mono"; font-size: 12px; color: $muted; }
QScrollBar:vertical { background: transparent; width: 10px; margin: 4px 2px; }
QScrollBar::handle:vertical { background: $border; border-radius: 3px; min-height: 30px; }
QScrollBar:horizontal { background: transparent; height: 10px; margin: 2px 4px; }
QScrollBar::handle:horizontal { background: $border; border-radius: 3px; min-width: 30px; }
QScrollBar::add-line, QScrollBar::sub-line { height: 0; width: 0; }
QScrollBar::add-page, QScrollBar::sub-page { background: transparent; }
QMenu { background: $surface; border: 1px solid $border; padding: 6px; }
QMenu::item { padding: 8px 20px; border-radius: 6px; }
QMenu::item:selected { background: $hover; }
QToolTip { background: $surface; color: $text; border: 1px solid $border; padding: 6px; }
QMessageBox QLabel { color: $text; }
""")


def stylesheet(name: str) -> str:
    return QSS.substitute(THEMES.get(name, THEMES[DEFAULT_THEME]))
