"""Vaykeys main window: one simple screen.

Vaykeys does one thing: with the cursor in Word or Outlook, press the hotkey,
type a surname, and the aanhef from that person's existing ID document is
inserted at the cursor. Documents are only read, never changed or created.
"""
import os
import platform
import sys
from pathlib import Path

from PySide6.QtCore import Qt, QMimeData, QObject, QTimer, Signal
from PySide6.QtGui import QKeySequence
from PySide6.QtWidgets import (
    QApplication, QCheckBox, QDialog, QFileDialog, QFrame, QHBoxLayout, QLineEdit,
    QMainWindow, QMenu, QMessageBox, QSystemTrayIcon, QVBoxLayout, QWidget, QKeySequenceEdit
)

from . import winapi
from .documents import AANHEF
from .library import Library
from .keys import press_combo
from .listeners import HotkeyManager
from .store import Store
from .themes import THEMES, DEFAULT_THEME, stylesheet
from .widgets import DocPickerDialog, ThemePreview, button, card, label, make_icon, KeyBadge

APP_NAME = "Vaykeys"
VERSION = "1.5"
DEFAULT_HOTKEY = "Ctrl+Alt+B"


class Bridge(QObject):
    """Moves hotkey presses from the listener thread to the Qt main thread."""
    open_picker = Signal()


class HotkeyEdit(QWidget):
    """Key-sequence field limited to one combination."""
    changed = Signal(str)

    def __init__(self):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        self.edit = QKeySequenceEdit()
        inner = self.edit.findChild(QLineEdit)
        if inner:
            inner.setPlaceholderText("Klik hier en druk de toetsen in…")
        self.edit.editingFinished.connect(self._finish)
        lay.addWidget(self.edit, 1)

    def _finish(self):
        self.set_text(self.edit.keySequence().toString(QKeySequence.PortableText).split(", ")[0])

    def set_text(self, text):
        self.edit.blockSignals(True)
        self.edit.setKeySequence(QKeySequence(text or ""))
        self.edit.blockSignals(False)
        self.changed.emit(self.text())

    def text(self):
        return self.edit.keySequence().toString(QKeySequence.PortableText).split(", ")[0]


class MainWindow(QMainWindow):
    def __init__(self, store=None, start_listeners=True):
        super().__init__()
        self.store = store or Store()
        self.theme_key = self.store.get_setting("theme", DEFAULT_THEME)
        if self.theme_key not in THEMES:
            self.theme_key = DEFAULT_THEME
        self.paused = self.store.get_setting("paused", "0") == "1"
        self.listeners_ok = False
        self.picker_open = False

        self.bridge = Bridge()
        self.bridge.open_picker.connect(self.open_picker)
        self.hotkeys = HotkeyManager()

        self.library = Library(dict(AANHEF, folder=self.store.get_setting("folder", AANHEF["folder"])))
        self.library.indexed.connect(self.update_folder_info)

        self.setWindowTitle(APP_NAME)
        self.resize(720, 840)
        self.setMinimumSize(640, 700)
        self._build()
        self._build_tray()
        self.apply_theme(self.theme_key)
        self.update_folder_info()
        if start_listeners:
            self.start_listeners()
        else:
            self.update_status()

    # ------------------------------------------------------------------ UI
    def _build(self):
        root = QWidget()
        root.setObjectName("page")
        self.setCentralWidget(root)
        lay = QVBoxLayout(root)
        lay.setContentsMargins(28, 24, 28, 20)
        lay.setSpacing(14)

        head = QHBoxLayout()
        self.logo = label("")
        self.logo.setFixedSize(40, 40)
        head.addWidget(self.logo)
        names = QVBoxLayout()
        names.setSpacing(0)
        names.addWidget(label(APP_NAME, "brand"))
        names.addWidget(label("Aanhef uit je ID-documenten, waar je cursor staat", "brandSub"))
        head.addLayout(names)
        head.addStretch()
        self.status_pill = label("● Actief", "pill")
        head.addWidget(self.status_pill)
        lay.addLayout(head)

        # How it works
        c, l = card(10)
        l.addWidget(label("ZO WERKT HET", "caption"))
        self.how_rows = []
        steps = [
            ("1", "Zet je cursor in Word of Outlook, op de plek waar de aanhef moet komen."),
            ("2", None),
            ("3", "Typ de achternaam (hoofdletters of kleine letters, maakt niet uit) en druk Enter. Klaar."),
        ]
        for n, text in steps:
            row = QHBoxLayout()
            row.setSpacing(10)
            num = label(n, "h2")
            num.setFixedWidth(18)
            row.addWidget(num, 0, Qt.AlignTop)
            if text:
                row.addWidget(label(text, None, wrap=True), 1)
            else:
                row.addWidget(label("Druk", None))
                self.badge1 = KeyBadge("")
                row.addWidget(self.badge1)
                row.addWidget(label("— er opent een klein venster.", None))
                row.addStretch()
            l.addLayout(row)
        note = label("Vaykeys schrijft zelf niets bij en verandert niets aan je documenten.", "help")
        l.addWidget(note)
        lay.addWidget(c)

        # Folder
        c, l = card(8)
        l.addWidget(label("MAP MET DE DOCUMENTEN", "caption"))
        row = QHBoxLayout()
        self.folder_edit = QLineEdit(self.store.get_setting("folder", AANHEF["folder"]))
        self.folder_edit.setReadOnly(True)
        change = button("Wijzigen…", "quiet")
        change.clicked.connect(self.choose_folder)
        row.addWidget(self.folder_edit, 1)
        row.addWidget(change)
        l.addLayout(row)
        self.folder_info = label("", "help", wrap=True)
        l.addWidget(self.folder_info)
        lay.addWidget(c)

        # Hotkeys
        c, l = card(8)
        l.addWidget(label("SNELTOETS", "caption"))
        self.hk1 = HotkeyEdit()
        # "hotkey" replaces the two keys of v1.1/v1.2 (hotkey_1 / hotkey_2), so everyone starts on Ctrl+Alt+B.
        self.hk1.set_text(self.store.get_setting("hotkey", DEFAULT_HOTKEY))
        self.hk1.changed.connect(lambda t: self.save_hotkey("hotkey", t))
        l.addWidget(self.hk1)
        l.addWidget(label("Om te wijzigen: klik in het vak en druk de nieuwe combinatie in.", "help", wrap=True))
        lay.addWidget(c)

        # Style
        c, l = card(8)
        l.addWidget(label("STIJL", "caption"))
        row = QHBoxLayout()
        row.setSpacing(10)
        self.theme_cards = {}
        for key, t in THEMES.items():
            frame = QFrame()
            frame.setObjectName("themeCard")
            fl = QVBoxLayout(frame)
            fl.setContentsMargins(8, 8, 8, 8)
            fl.setSpacing(6)
            prev = ThemePreview(key)
            prev.setMinimumHeight(70)
            prev.setMaximumHeight(70)
            fl.addWidget(prev)
            b = button(t["title"], "quiet")
            b.clicked.connect(lambda _=False, k=key: self.apply_theme(k))
            fl.addWidget(b)
            self.theme_cards[key] = (frame, b)
            row.addWidget(frame, 1)
        l.addLayout(row)
        lay.addWidget(c)

        # Bottom
        bottom = QHBoxLayout()
        self.autostart = QCheckBox("Automatisch starten met Windows")
        self.autostart.setChecked(self.store.get_setting("autostart", "0") == "1")
        self.autostart.toggled.connect(self.toggle_autostart)
        bottom.addWidget(self.autostart)
        bottom.addStretch()
        self.pause_btn = button("Pauzeren", "quiet")
        self.pause_btn.clicked.connect(self.toggle_pause)
        bottom.addWidget(self.pause_btn)
        test = button("Proberen")
        test.setToolTip("Opent het zoekvenster hier, zonder iets in te voegen")
        test.clicked.connect(self.try_it)
        bottom.addWidget(test)
        lay.addLayout(bottom)
        self.footer = label("", "help", wrap=True)
        lay.addWidget(self.footer)
        lay.addStretch()

    def _build_tray(self):
        self.tray = None
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray = QSystemTrayIcon(self)
        menu = QMenu()
        menu.addAction("Vaykeys openen", self.show_window)
        self.tray_pause = menu.addAction("Pauzeren", self.toggle_pause)
        menu.addSeparator()
        menu.addAction("Afsluiten", self.quit_app)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(lambda r: self.show_window() if r == QSystemTrayIcon.Trigger else None)
        self.tray.setToolTip(APP_NAME)
        self.tray.show()

    # ------------------------------------------------------------- state
    def apply_theme(self, key):
        self.theme_key = key
        self.store.set_setting("theme", key)
        QApplication.instance().setStyleSheet(stylesheet(key))
        icon = make_icon(key)
        self.setWindowIcon(icon)
        QApplication.instance().setWindowIcon(icon)
        self.logo.setPixmap(icon.pixmap(40, 40))
        for k, (frame, b) in self.theme_cards.items():
            frame.setProperty("active", k == key)
            frame.style().unpolish(frame)
            frame.style().polish(frame)
            b.setText(("✓  " if k == key else "") + THEMES[k]["title"])
        self.update_status()

    def hotkey_list(self):
        return [self.hk1.text()] if self.hk1.text() else []

    def update_status(self):
        keys = self.hotkey_list()
        self.badge1.setText(keys[0] if keys else "—")
        if self.paused:
            text, obj = "❚❚ Gepauzeerd", "pillOff"
            self.footer.setText("Vaykeys staat op pauze: de sneltoetsen doen nu niets.")
        elif not self.listeners_ok:
            text, obj = "○ Niet actief", "pillOff"
            self.footer.setText(getattr(self, "listener_error", "") or "De sneltoetsen zijn nog niet gestart.")
        else:
            text, obj = "● Actief", "pill"
            self.footer.setText("Je mag dit venster sluiten: Vaykeys blijft werken. Je vindt het icoon rechtsonder "
                                "bij de klok (rechtsklik om af te sluiten).")
        self.status_pill.setText(text)
        self.status_pill.setObjectName(obj)
        self.status_pill.style().unpolish(self.status_pill)
        self.status_pill.style().polish(self.status_pill)
        self.pause_btn.setText("Hervatten" if self.paused else "Pauzeren")
        if self.tray:
            self.tray.setIcon(make_icon(self.theme_key, paused=self.paused or not self.listeners_ok))
            self.tray_pause.setText("Hervatten" if self.paused else "Pauzeren")
            self.tray.setToolTip(f"{APP_NAME} — {text[2:]}")

    def update_folder_info(self):
        lib = self.library
        if lib.entries is None:
            self.folder_info.setText("De map wordt doorzocht…")
        elif lib.error:
            self.folder_info.setText("⚠  Deze map bestaat niet op deze computer. Kies de juiste map met Wijzigen…")
        else:
            self.folder_info.setText(f"{lib.total} documenten gevonden, waarvan {len(lib.entries)} ID-documenten. "
                                     "Ook submappen worden doorzocht. Vaykeys opent ze alleen om te lezen.")

    def choose_folder(self):
        path = QFileDialog.getExistingDirectory(self, "Kies de map met de documenten", self.folder_edit.text())
        if path:
            self.folder_edit.setText(str(Path(path)))
            self.store.set_setting("folder", str(Path(path)))
            self.library.set_folder(str(Path(path)))
            self.update_folder_info()

    def save_hotkey(self, key, text):
        self.store.set_setting(key, text)
        if hasattr(self, "pause_btn"):
            self.start_listeners()

    # ---------------------------------------------------------- hotkeys
    def start_listeners(self):
        self.hotkeys.stop()
        self.listener_error = ""
        if self.paused:
            self.listeners_ok = True
            self.update_status()
            return
        try:
            errors = self.hotkeys.apply({k: self.bridge.open_picker.emit for k in self.hotkey_list()})
            self.listener_error = "  ".join(errors)
            self.listeners_ok = not errors
        except Exception as exc:
            self.listeners_ok = False
            self.listener_error = f"⚠  De sneltoets kon niet starten: {exc}"
        self.update_status()
        if not self.listeners_ok and self.listener_error:
            if self.tray:
                self.tray.showMessage(APP_NAME, self.listener_error.replace("⚠  ", ""),
                                      QSystemTrayIcon.MessageIcon.Warning)
            if self.isVisible():
                QMessageBox.warning(self, APP_NAME, self.listener_error.replace("⚠  ", ""))

    def toggle_pause(self):
        self.paused = not self.paused
        self.store.set_setting("paused", "1" if self.paused else "0")
        self.start_listeners()

    # ----------------------------------------------------------- picking
    def block(self):
        return dict(AANHEF, folder=self.folder_edit.text())

    def open_picker(self):
        if self.picker_open:
            return
        self.picker_open = True
        target = winapi.foreground_window()  # Word / Outlook, where the cursor is
        try:
            dialog = DocPickerDialog(self.block(), library=self.library)
            if dialog.exec() == QDialog.DialogCode.Accepted and dialog.selected_text:
                self.insert_text(dialog.selected_text, target)
        finally:
            self.picker_open = False

    def try_it(self):
        dialog = DocPickerDialog(self.block(), self, test_mode=True, library=self.library)
        if dialog.exec() == QDialog.DialogCode.Accepted and dialog.selected_text:
            QMessageBox.information(self, APP_NAME,
                                    f"Gevonden in {dialog.selected_path.name}:\n\n{dialog.selected_text}\n\n"
                                    "Met de sneltoets in Word of Outlook komt deze tekst op de plek van je cursor.")

    def insert_text(self, text, target_hwnd):
        """Paste *text* at the cursor of the window that was active, then restore the clipboard."""
        clipboard = QApplication.clipboard()
        backup = QMimeData()
        current = clipboard.mimeData()
        if current is not None:
            for fmt in current.formats():
                backup.setData(fmt, current.data(fmt))
        clipboard.setText(text)

        def restore():
            clipboard.setMimeData(backup)

        def paste():
            try:
                press_combo(_keyboard(), "Ctrl+V")
                QTimer.singleShot(1500, restore)
            except Exception:
                # Paste failed: leave the aanhef on the clipboard so Ctrl+V by hand works.
                if self.tray:
                    self.tray.showMessage(APP_NAME, "De aanhef staat op het klembord. Plak met Ctrl+V.")

        def focus_target():
            if target_hwnd and winapi.IS_WINDOWS:
                try:
                    winapi.activate(target_hwnd)
                except Exception:
                    pass
            QTimer.singleShot(150, paste)

        QTimer.singleShot(120, focus_target)

    # ----------------------------------------------------------- settings
    def toggle_autostart(self, on):
        self.store.set_setting("autostart", "1" if on else "0")
        if platform.system() != "Windows":
            return
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run", 0,
                             winreg.KEY_SET_VALUE)
        if on:
            if getattr(sys, "frozen", False):
                cmd = f'"{sys.executable}" --minimized'
            else:
                exe = Path(sys.executable).with_name("pythonw.exe")
                exe = exe if exe.exists() else Path(sys.executable)
                cmd = f'"{exe}" "{Path(sys.argv[0]).resolve()}" --minimized'
            winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, cmd)
        else:
            try:
                winreg.DeleteValue(key, APP_NAME)
            except FileNotFoundError:
                pass
        winreg.CloseKey(key)

    # ----------------------------------------------------------- lifecycle
    def show_window(self):
        self.library.refresh_if_old()
        self.update_folder_info()
        self.showNormal()
        self.raise_()
        self.activateWindow()
        if winapi.IS_WINDOWS:
            try:
                winapi.activate(int(self.winId()))
            except Exception:
                pass

    def closeEvent(self, event):
        if self.tray and not getattr(self, "_quitting", False):
            event.ignore()
            self.hide()
            if self.store.get_setting("tray_hint_shown") != "1":
                self.tray.showMessage(APP_NAME, "Vaykeys werkt verder op de achtergrond. "
                                                "Rechtsklik op dit icoon om af te sluiten.")
                self.store.set_setting("tray_hint_shown", "1")
            return
        self.quit_app()

    def quit_app(self):
        self._quitting = True
        self.hotkeys.stop()
        self.library.close()
        if self.tray:
            self.tray.hide()
        QApplication.instance().quit()


_KB = None


def _keyboard():
    global _KB
    if _KB is None:
        from pynput.keyboard import Controller
        _KB = Controller()
    return _KB
